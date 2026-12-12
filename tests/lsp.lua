-- Run from an example project, with its main file open in the configured editor.
local function check()
  assert(vim.v.errmsg == "", vim.v.errmsg)
  local buf = vim.api.nvim_get_current_buf()
  local samples = {
    c = { "clangd", "answer" }, cpp = { "clangd", "doubled" },
    python = { "basedpyright", "doubled" }, rust = { "rust_analyzer", "doubled" },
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
        if uri and vim.startswith(vim.uri_to_fname(uri), src .. "/") then return true end
      end
    end)
  elseif server == "basedpyright" then
    local python = require("dap").configurations.python[1].pythonPath()
    assert(client.settings.python.pythonPath == python, "BasedPyright and DAP use different interpreters")
    local venv = vim.env.VIRTUAL_ENV or (client.root_dir .. "/.venv")
    if vim.fn.executable(venv .. "/bin/python") == 1 then
      assert(python == venv .. "/bin/python", "Expected project interpreter, got " .. python)
    end
  end
  assert(vim.fn.search(symbol .. "(", "w") > 0, "Example function call missing")
  local params = vim.lsp.util.make_position_params(0, client.offset_encoding)
  await("Definition missing", function()
    local result = request(client, "textDocument/definition", params)
    return type(result) == "table" and next(result) ~= nil
  end)
  local rename = vim.deepcopy(params)
  rename.newName = "renamed_demo"
  local touched
  await("Rename missed a project file", function()
    local edit = request(client, "textDocument/rename", rename)
    if type(edit) ~= "table" then return false end
    touched = {}
    for uri in pairs(edit.changes or {}) do touched[uri] = true end
    for _, change in ipairs(edit.documentChanges or {}) do
      if change.textDocument then touched[change.textDocument.uri] = true end
    end
    return vim.tbl_count(touched) >= (server == "clangd" and 3 or 2)
  end)
  local formatter = vim.bo.filetype == "python" and "ruff" or server
  await("Formatter missing", function() return client_for(formatter) and client_for(formatter).initialized end)
  local line = vim.api.nvim_get_current_line()
  vim.api.nvim_set_current_line(line .. "   ")
  await("Formatter returned no edits for trailing whitespace", function()
    local edits = request(client_for(formatter), "textDocument/formatting", {
      textDocument = params.textDocument, options = { tabSize = 4, insertSpaces = true },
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
    if type(items) ~= "table" then return false end
    for _, item in ipairs(items.items or items) do
      if item.label:find(symbol, 1, true) then return true end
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
            textDocument = params.textDocument, range = original.range, context = { diagnostics = { original } },
          })
          for _, action in ipairs(type(actions) == "table" and actions or {}) do
            if action.kind == "quickfix" then return true end
          end
        end
      end
    end)
  end
  vim.api.nvim_buf_set_lines(buf, 0, 0, false, { "!!! illegal syntax !!!" })
  await("Syntax diagnostic missing", function()
    for _, diagnostic in ipairs(vim.diagnostic.get(buf, { lnum = 0 })) do
      if diagnostic.severity == vim.diagnostic.severity.ERROR then return true end
    end
  end)
  print(server .. ": definition, rename (" .. vim.tbl_count(touched) .. " files), format, completion, diagnostics OK")
end
local ok, failure = pcall(check)
if not ok then print(failure); vim.cmd("cquit 1") else vim.cmd("qa!") end
