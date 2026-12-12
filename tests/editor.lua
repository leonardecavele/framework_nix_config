-- Exercise the installed Neovim wrapper with no user plugins or parser cache.
local function check_gdb(adapter)
  local function request(seq, command)
    local body = vim.json.encode({
      seq = seq, type = "request", command = command, arguments = { adapterID = adapter.command },
    })
    return ("Content-Length: %d\r\n\r\n%s"):format(#body, body)
  end
  local result = vim.system({ adapter.command, unpack(adapter.args) }, {
    stdin = request(1, "initialize") .. request(2, "disconnect"),
  }):wait(10000)
  assert(result.code == 0, adapter.command .. ": " .. result.stderr)
  local len, start = result.stdout:match("Content%-Length: (%d+)\r\n\r\n()")
  assert(len, "No DAP response from " .. adapter.command)
  local reply = vim.json.decode(result.stdout:sub(start, start + tonumber(len) - 1))
  assert(reply.command == "initialize" and reply.success, vim.inspect(reply))
end

local function check()
  assert(vim.v.errmsg == "", vim.v.errmsg)
  assert(vim.fn.exists(":FzfLua") == 2, "FzfLua command missing")
  for _, name in ipairs({ "blink.cmp", "gitsigns", "dap", "dapui", "nio" }) do
    require(name)
  end
  for _, lang in ipairs({ "c", "cpp", "rust", "python", "bash", "lua", "nix", "toml", "json", "yaml" }) do
    assert(vim.treesitter.language.add(lang))
    assert(vim.treesitter.query.get(lang, "highlights"), "No highlighting for " .. lang)
  end
  local dap = require("dap")
  for _, lang in ipairs({ "c", "cpp", "rust", "python" }) do
    local adapter = dap.adapters[dap.configurations[lang][1].type]
    assert(vim.fn.executable(adapter.command) == 1, "Missing adapter for " .. lang)
    if lang == "c" or lang == "rust" then check_gdb(adapter) end
  end
  for _, sample in ipairs({
    { "test.sh", "bashls", "if true;then echo ok;fi" },
    { "test.lua", "lua_ls", "local x=1" },
    { "test.nix", "nixd", "{ x=1; }" },
  }) do
    local filename, name, line = unpack(sample)
    local file = vim.fn.tempname() .. "-" .. filename
    vim.fn.writefile({ line }, file)
    vim.cmd.edit(file)
    local buf = vim.api.nvim_get_current_buf()
    assert(vim.wait(20000, function()
      local client = vim.lsp.get_clients({ bufnr = buf, name = name })[1]
      return client and client.initialized and client:supports_method("textDocument/formatting", buf)
    end, 100), "Missing formatter for " .. name)
    vim.lsp.buf.format({ bufnr = buf, timeout_ms = 10000 })
    assert(vim.bo.modified, "No formatting edits from " .. name)
    vim.cmd("bwipeout!")
  end
  -- Blink installs buffer-local mappings on the first insert.
  vim.api.nvim_exec_autocmds("InsertEnter", { buffer = 0 })
  for _, key in ipairs({ "<M-/>", "<C-y>", "<C-n>", "<C-p>" }) do
    local mapping = vim.fn.maparg(key, "i", false, true)
    assert(mapping.buffer == 1 and mapping.callback, "Completion mapping missing: " .. key)
  end
  assert(vim.fn.maparg("<C-Space>", "i", false, true).lhs == nil, "Ctrl+Space belongs to Zellij")
  print("Plugins, completion mappings, parsers, adapters and Bash/Lua/Nix formatting OK")
end
local ok, failure = pcall(check)
if not ok then print(failure); vim.cmd("cquit 1") else vim.cmd("qa!") end
