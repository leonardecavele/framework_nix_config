local function check()
  local dap = require("dap")
  local python = dap.configurations.python[1].pythonPath()
  vim.api.nvim_win_set_cursor(0, { 6, 0 })
  local original_windows = #vim.api.nvim_list_wins()
  dap.set_breakpoint("value == 42")
  dap.run(dap.configurations.python[1])
  assert(vim.wait(40000, function() return dap.session() and dap.session().current_frame end), "breakpoint wait expired")
  local session = dap.session()
  assert(session.current_frame.line == 6, vim.inspect(session.current_frame))
  local function evaluate(expression)
    local result
    session:request("evaluate", {
      expression = expression, frameId = session.current_frame.id, context = "watch",
    }, function(err, response)
      assert(not err, vim.inspect(err))
      result = response.result
    end)
    assert(vim.wait(5000, function() return result ~= nil end), "No result for " .. expression)
    return result
  end
  assert(evaluate("value") == "42", "Unexpected value at breakpoint")
  assert(evaluate("__import__('sys').executable == " .. vim.json.encode(python)) == "True",
    "debugpy did not launch " .. python)
  assert(#vim.api.nvim_list_wins() > original_windows, "panels missing")
  dap.continue()
  assert(vim.wait(10000, function() return not dap.session() end), "session did not end")
  assert(vim.wait(5000, function() return #vim.api.nvim_list_wins() == original_windows end), "panels still open")
  print("Conditional breakpoint on main.py:6, watch value = 42, panels open; process continued and ended")
end
local ok, err = pcall(check)
if not ok then print(err); vim.cmd("cquit 1") else vim.cmd("qa!") end
