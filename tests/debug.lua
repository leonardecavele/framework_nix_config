local function check()
  local dap = require("dap")
  local lang = vim.bo.filetype
  local examples = {
    c = { 7, "build/c-demo" },
    cpp = { 7, "build/cpp-demo" },
    rust = { 5, "target/debug/debug-demo" },
    python = { 6 },
  }
  local line, binary = unpack(assert(examples[lang]))
  local config = vim.deepcopy(dap.configurations[lang][1])
  if binary then
    config.program = vim.fn.fnamemodify(binary, ":p")
    assert(vim.fn.executable(config.program) == 1, "Build " .. binary .. " with debug symbols first")
  end
  local file = vim.api.nvim_buf_get_name(0)
  vim.api.nvim_win_set_cursor(0, { line, 0 })
  local original_windows = #vim.api.nvim_list_wins()
  dap.set_breakpoint("value == 42")
  require("framework.run").launch(config, nil, true)
  assert(
    vim.wait(40000, function()
      return dap.session() and dap.session().current_frame
    end),
    "breakpoint wait expired"
  )
  local session = dap.session()
  local frame = session.current_frame
  assert(frame.line == line and frame.source.path == file, vim.inspect(frame))
  local function evaluate(expression)
    local result
    session:request("evaluate", {
      expression = expression,
      frameId = session.current_frame.id,
      context = "watch",
    }, function(err, response)
      assert(not err, vim.inspect(err))
      result = response.result
    end)
    assert(
      vim.wait(5000, function()
        return result ~= nil
      end),
      "No result for " .. expression
    )
    return result
  end
  assert(evaluate("value") == "42", "Unexpected value at breakpoint")
  if lang == "python" then
    local python = config.pythonPath()
    assert(
      evaluate("__import__('sys').executable == " .. vim.json.encode(python)) == "True",
      "debugpy did not launch " .. python
    )
  end
  assert(#vim.api.nvim_list_wins() > original_windows, "panels missing")
  dap.continue()
  assert(
    vim.wait(10000, function()
      return not dap.session()
    end),
    "session did not end"
  )
  assert(
    vim.wait(5000, function()
      return #vim.api.nvim_list_wins() == original_windows
    end),
    "panels still open"
  )
  print(lang .. ": conditional breakpoint, watch value = 42, panels and resume OK")
end
local ok, err = pcall(check)
if not ok then
  print(err)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
