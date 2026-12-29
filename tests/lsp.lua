-- Run from an example project, with its main file open in the configured editor.
local function check()
  assert(vim.v.errmsg == "", vim.v.errmsg)
  local buf = vim.api.nvim_get_current_buf()
  local samples = {
    c = { "clangd", "answer" },
    cpp = { "clangd", "doubled" },
    python = { "basedpyright", "doubled" },
    rust = { "rust_analyzer", "doubled" },
  }
  local server, symbol = unpack(assert(samples[vim.bo.filetype]))
  local function await(message, predicate)
    assert(vim.wait(40000, predicate, 250), message)
  end
  local function client_for(name)
    return vim.lsp.get_clients({ bufnr = buf, name = name })[1]
  end
  await("LSP did not attach: " .. server, function()
    return client_for(server) and client_for(server).initialized
  end)
  local client = client_for(server)
  local function request(target, method, params)
    local response = target:request_sync(method, params, 10000, buf)
    return response and not response.err and response.result
  end
  if server == "rust_analyzer" then
    assert(vim.fn.search("println!", "w") > 0)
    local pos = vim.lsp.util.make_position_params(0, client.offset_encoding)
    local src = assert(vim.env.RUST_SRC_PATH, "Missing RUST_SRC_PATH")
    await("Cannot navigate to the packaged Rust standard library", function()
      local result = request(client, "textDocument/definition", pos)
      for _, location in ipairs(type(result) == "table" and result or {}) do
        local uri = location.targetUri or location.uri
        if uri and vim.startswith(vim.uri_to_fname(uri), src .. "/") then
          return true
        end
      end
    end)
  elseif server == "basedpyright" then
    local python = require("dap").configurations.python[1].pythonPath()
    assert(client.settings.python.pythonPath == python, "BasedPyright and DAP use different interpreters")
    local function python_info()
      return vim.api.nvim_exec2("PythonInfo", { output = true }).output
    end
    assert(python_info() == vim.fn.fnamemodify(python, ":~"))
    local venv = vim.env.VIRTUAL_ENV or (client.root_dir .. "/.venv")
    if vim.fn.executable(venv .. "/bin/python") == 1 then
      assert(python == venv .. "/bin/python", "Expected project interpreter, got " .. python)
      local previous = vim.env.VIRTUAL_ENV
      vim.env.VIRTUAL_ENV = vim.fs.dirname(vim.fs.dirname(vim.fn.exepath("python3")))
      if vim.env.VIRTUAL_ENV ~= venv and vim.fn.executable(vim.env.VIRTUAL_ENV .. "/bin/python") == 1 then
        assert(python_info():find("restart BasedPyright", 1, true))
      end
      vim.env.VIRTUAL_ENV = previous
    end
  end
  assert(vim.fn.search(symbol .. "(", "w") > 0, "Example function call missing")
  local params = vim.lsp.util.make_position_params(0, client.offset_encoding)
  await("Definition missing", function()
    local result = request(client, "textDocument/definition", params)
    for _, location in ipairs(type(result) == "table" and result or {}) do
      local path = vim.uri_to_fname(location.targetUri or location.uri)
      if vim.fs.basename(path):match("^answer%.") then
        return true
      end
    end
  end)
  local references = vim.tbl_extend("force", params, { context = { includeDeclaration = true } })
  local source = vim.uri_to_fname(params.textDocument.uri)
  local found = false
  assert(client:request("textDocument/references", references, function(err, result)
    if err then
      return
    end
    for _, location in ipairs(type(result) == "table" and result or {}) do
      if vim.uri_to_fname(location.uri) == source and location.range.start.line == params.position.line then
        found = true
      end
    end
  end, buf))
  await("Find usages missed the example call", function()
    return found
  end)
  local window = vim.api.nvim_get_current_win()
  local preview = vim.fn.maparg(" pd", "n", false, true).callback
  preview()
  local function has_preview()
    for _, win in ipairs(vim.api.nvim_list_wins()) do
      if vim.api.nvim_win_get_config(win).relative ~= "" then
        return true
      end
    end
  end
  await("No floating definition", has_preview)
  assert(vim.api.nvim_get_current_win() == window and vim.api.nvim_get_current_buf() == buf)
  preview()
  assert(not has_preview(), "Preview stayed open")
  local rename = vim.deepcopy(params)
  rename.newName = "renamed_demo"
  local touched
  await("Rename missed a project file", function()
    local edit = request(client, "textDocument/rename", rename)
    if type(edit) ~= "table" then
      return false
    end
    touched = {}
    local function record(uri, edits)
      for _, change in ipairs(edits) do
        if change.newText == rename.newName then
          touched[vim.fs.basename(vim.uri_to_fname(uri))] = true
        end
      end
    end
    for uri, edits in pairs(edit.changes or {}) do
      record(uri, edits)
    end
    for _, change in ipairs(edit.documentChanges or {}) do
      if change.textDocument then
        record(change.textDocument.uri, change.edits)
      end
    end
    local ext = vim.fn.expand("%:e")
    local header = ({ c = "answer.h", cpp = "answer.hpp" })[ext]
    return touched["main." .. ext] and touched["answer." .. ext] and (not header or touched[header])
  end)
  local api = vim.api
  local source_lines = api.nvim_buf_get_lines(buf, 0, -1, false)
  -- A late reply with unversioned edits must not be offered after a saved edit.
  local insertion = { range = { start = params.position, ["end"] = params.position }, newText = "late" }
  local late = { changes = { [params.textDocument.uri] = { insertion } } }
  client.handlers["textDocument/rename"](nil, late, {
    client_id = client.id,
    bufnr = buf,
    version = vim.lsp.util.buf_versions[buf] - 1,
    params = rename,
  })
  assert(api.nvim_get_current_buf() == buf, "Accepted a stale rename")
  local function review()
    vim.lsp.buf.rename(rename.newName, { name = server })
    await("Rename did not open a diff", function()
      return vim.b.framework_panel == "review"
    end)
    local diff = table.concat(api.nvim_buf_get_lines(0, 0, -1, false), "\n")
    for filename in pairs(touched) do
      assert(diff:find(filename, 1, true), diff)
    end
    assert(diff:find("+", 1, true) and diff:find(rename.newName, 1, true), diff)
  end
  review()
  vim.fn.maparg("q", "n", false, true).callback()
  assert(not vim.bo.modified and vim.deep_equal(source_lines, api.nvim_buf_get_lines(buf, 0, -1, false)))
  review()
  vim.fn.maparg("<CR>", "n", false, true).callback()
  local edited = {}
  for _, info in ipairs(vim.fn.getbufinfo({ bufmodified = 1 })) do
    local name = vim.fs.basename(info.name)
    assert(touched[name], name)
    local lines = api.nvim_buf_get_lines(info.bufnr, 0, -1, false)
    assert(table.concat(lines, "\n"):find(rename.newName, 1, true), name)
    assert(not table.concat(vim.fn.readfile(info.name), "\n"):find(rename.newName, 1, true))
    if info.bufnr == buf and table.concat(source_lines, "\n"):find("unrelated", 1, true) then
      assert(
        lines[#lines] == source_lines[#source_lines] and lines[#lines]:find(symbol, 1, true),
        "Shadowed name changed"
      )
    end
    edited[name] = true
    api.nvim_buf_call(info.bufnr, function()
      vim.cmd("edit!")
    end)
  end
  assert(vim.deep_equal(edited, touched), vim.inspect(edited))
  api.nvim_win_set_cursor(window, { params.position.line + 1, params.position.character })
  local formatter = vim.bo.filetype == "python" and "ruff" or server
  await("Formatter missing", function()
    return client_for(formatter) and client_for(formatter).initialized
  end)
  local line = vim.api.nvim_get_current_line()
  vim.api.nvim_set_current_line(line .. "   ")
  await("Formatter returned no edits for trailing whitespace", function()
    local edits = request(client_for(formatter), "textDocument/formatting", {
      textDocument = params.textDocument,
      options = { tabSize = 4, insertSpaces = true },
    })
    return type(edits) == "table" and #edits > 0
  end)
  vim.api.nvim_set_current_line(line)
  local col = params.position.character
  local prefix = symbol:sub(1, 3)
  vim.api.nvim_set_current_line(line:sub(1, col) .. prefix .. line:sub(col + #symbol + 1))
  params.position.character = col + #prefix
  await("Completion missing: " .. symbol, function()
    local items = request(client, "textDocument/completion", params)
    if type(items) ~= "table" then
      return false
    end
    for _, item in ipairs(items.items or items) do
      if item.label:find(symbol, 1, true) then
        return true
      end
    end
  end)
  vim.api.nvim_set_current_line(line)
  if vim.bo.filetype == "python" then
    vim.api.nvim_buf_set_lines(buf, 0, 0, false, { "import os" })
    await("Ruff quick fix missing", function()
      for _, diag in ipairs(vim.diagnostic.get(buf, { lnum = 0 })) do
        if diag.code == "F401" then
          local original = diag.user_data.lsp
          local actions = request(client_for("ruff"), "textDocument/codeAction", {
            textDocument = params.textDocument,
            range = original.range,
            context = { diagnostics = { original } },
          })
          for _, action in ipairs(type(actions) == "table" and actions or {}) do
            if action.kind == "quickfix" then
              return true
            end
          end
        end
      end
    end)
  end
  vim.api.nvim_buf_set_lines(buf, 0, 0, false, { "!!! illegal syntax !!!" })
  await("Syntax diagnostic missing", function()
    for _, diagnostic in ipairs(vim.diagnostic.get(buf, { lnum = 0 })) do
      if diagnostic.severity == vim.diagnostic.severity.ERROR then
        return true
      end
    end
  end)
  local function jump(panel, row)
    api.nvim_set_current_win(panel)
    api.nvim_win_set_cursor(panel, { row, 0 })
    api.nvim_feedkeys(vim.keycode("<CR>"), "x", false)
    await("Source jump failed", function()
      return api.nvim_get_current_buf() == buf
    end)
  end
  local panel, line_nr
  vim.cmd.Problems()
  await("Missing Trouble entry", function()
    for _, win in ipairs(api.nvim_list_wins()) do
      local b = api.nvim_win_get_buf(win)
      if vim.bo[b].filetype == "trouble" and api.nvim_buf_line_count(b) >= 3 then
        panel = win
        return true
      end
    end
  end)
  jump(panel, 3)
  assert(vim.fn.line(".") == 1, "Diagnostic jump missed syntax error")
  vim.cmd.FocusCode()
  assert(api.nvim_get_current_buf() == buf)
  vim.cmd("edit!")
  vim.cmd.Structure()
  await("Aerial missing main", function()
    for _, win in ipairs(api.nvim_list_wins()) do
      local b = api.nvim_win_get_buf(win)
      if vim.bo[b].filetype == "aerial" then
        for i, label in ipairs(api.nvim_buf_get_lines(b, 0, -1, false)) do
          if label:find("main") then
            panel, line_nr = win, i
            return true
          end
        end
      end
    end
  end)
  jump(panel, line_nr)
  assert(api.nvim_get_current_line():find("main"), "Symbol jump missed main")
  vim.cmd.FocusCode()
  print(
    server
      .. ": definition, rename ("
      .. vim.tbl_count(touched)
      .. " files), format, completion, diagnostics OK"
  )
end
local ok, failure = pcall(check)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
