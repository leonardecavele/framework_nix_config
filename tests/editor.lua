-- Exercise the installed Neovim wrapper with no user plugins or parser cache.
local function check_gdb(adapter)
  local function request(seq, command)
    local body = vim.json.encode({
      seq = seq,
      type = "request",
      command = command,
      arguments = { adapterID = adapter.command },
    })
    return ("Content-Length: %d\r\n\r\n%s"):format(#body, body)
  end
  local result = vim
    .system({ adapter.command, unpack(adapter.args) }, {
      stdin = request(1, "initialize") .. request(2, "disconnect"),
    })
    :wait(10000)
  assert(result.code == 0, adapter.command .. ": " .. result.stderr)
  local len, start = result.stdout:match("Content%-Length: (%d+)\r\n\r\n()")
  assert(len, "No DAP response from " .. adapter.command)
  local reply = vim.json.decode(result.stdout:sub(start, start + tonumber(len) - 1))
  assert(reply.command == "initialize" and reply.success, vim.inspect(reply))
end

local function check_interface()
  assert(vim.g.colors_name == "catppuccin-latte" and vim.o.colorcolumn == "80")
  assert(vim.o.mouse == "a" and vim.o.undofile and vim.o.clipboard == "unnamedplus")
  assert(not vim.bo.expandtab and vim.bo.shiftwidth == 4 and vim.bo.tabstop == 4)
  local palette = vim.g.framework_palette
  for group, color in pairs({
    LineNr = palette.textMuted,
    CursorLineNr = palette.accentText,
    PmenuSel = palette.onAccent,
  }) do
    local hl = vim.api.nvim_get_hl(0, { name = group, link = false })
    assert(hl.fg == tonumber(color:sub(2), 16), group)
  end
  assert(
    vim.api.nvim_get_hl(0, { name = "PmenuSel", link = false }).bg == tonumber(palette.accent:sub(2), 16)
  )
  for _, name in ipairs({ "Normal", "NormalFloat", "Pmenu", "ColorColumn" }) do
    local hl = vim.api.nvim_get_hl(0, { name = name, link = false })
    assert((hl.bg == nil) == (name == "Normal"), name)
  end
  for _, command in ipairs({
    "Shortcuts",
    "Settings",
    "Actions",
    "PythonInfo",
    "Codex",
    "CodexFix",
    "CodexExplain",
    "CodexReview",
    "CodexDoc",
    "Project",
    "GitPanel",
    "ProjectReplace",
    "Structure",
    "Problems",
    "BufferProblems",
    "TestDebug",
    "TestResults",
    "RunProject",
    "DebugProject",
    "Terminal",
  }) do
    assert(vim.fn.exists(":" .. command) == 2, command)
  end
  for _, state in ipairs({ false, true }) do
    vim.cmd.DiagnosticToggle()
    local cfg = vim.diagnostic.config()
    assert(cfg.virtual_text == state and cfg.signs and cfg.underline)
    vim.cmd.CompletionToggle()
    assert(require("blink.cmp.config").completion.menu.auto_show() == state)
  end
  -- Inspect the entries without launching a terminal UI or contacting Codex.
  local fzf, rows = package.loaded["fzf-lua"]
  package.loaded["fzf-lua"] = {
    fzf_exec = function(items)
      rows = table.concat(items, "\n")
    end,
  }
  vim.keymap.set("n", "<leader>zz", "<cmd>echo 1<CR>", { buffer = 0, desc = "Local fixture" })
  vim.cmd.Shortcuts()
  package.loaded["fzf-lua"] = fzf
  assert(rows:find("Local fixture") and rows:find("Copy line") and rows:find("Toggle inline diagnostics"))
  assert(rows:match("DAP%s+<F5>") and rows:match("Diagnostic%s+<Space>td"))
  for _, term in ipairs({
    "Toggle file tree",
    "Replace in project",
    "Select configuration",
    "Stage file",
    "Next file",
    "Toggle structure",
    "Workspace problems",
    "Toggle results",
    "Toggle project shell",
  }) do
    assert(rows:find(term, 1, true), term)
  end
  for key, command in pairs({
    ["<M-1>"] = "Project",
    ["<M-3>"] = "FindResults",
    ["<M-4>"] = "RunPanel",
    ["<M-6>"] = "Problems",
    ["<M-7>"] = "Structure",
    ["<M-9>"] = "GitPanel",
    ["<S-F9>"] = "DebugProject",
    ["<S-F10>"] = "RunProject",
    ["<M-F12>"] = "Terminal",
  }) do
    assert(vim.fn.maparg(key, "n"):find(command, 1, true), key)
  end
  local jobstart, job = vim.fn.jobstart
  vim.fn.jobstart = function(argv, opts)
    job = { argv, opts }
    return 1
  end
  local project = vim.fn.tempname()
  vim.fn.mkdir(project .. "/.git", "p")
  vim.fn.mkdir(project .. "/src")
  vim.fn.writefile(
    { "root = true", "[*]", "indent_size = 3", "indent_style = space" },
    project .. "/.editorconfig"
  )
  local file = project .. "/src/test context file"
  vim.fn.writefile({ "one", "two" }, file)
  vim.cmd.edit(file)
  assert(vim.bo.shiftwidth == 3 and vim.bo.expandtab, "EditorConfig must override the defaults")
  vim.api.nvim_win_set_cursor(0, { 2, 1 })
  vim.cmd.bdelete()
  vim.cmd.edit(file)
  assert(vim.fn.line(".") == 2, "Cursor not restored")
  vim.api.nvim_buf_set_lines(0, 0, 1, false, { "unsaved" })
  vim.cmd.CodexFix()
  assert(not job and vim.bo.modified)
  vim.cmd("edit!")
  vim.fn.writefile({ "external" }, file)
  vim.cmd.CodexReview()
  assert(not job and vim.fn.getline(1) == "one")
  vim.fn.writefile({ "one", "two" }, file)
  vim.cmd("2CodexExplain")
  vim.fn.jobstart = jobstart
  assert(job[1][1] == "codex" and vim.list_contains(job[1], "read-only"))
  assert(job[2].term and job[2].cwd == project)
  assert(job[1][#job[1]]:find('"src/test context file" lines 2-2', 1, true))
  vim.cmd.stopinsert()
  vim.cmd.close()
  vim.fn.setreg("a", { "literal", ":let g:should_not_run = 1" }, "V")
  vim.cmd("2CodexPreview a")
  assert(vim.b.framework_panel == "review")
  vim.fn.maparg("q", "n", false, true).callback()
  assert(not vim.bo.modified)
  vim.cmd("2CodexPreview a")
  vim.fn.maparg("<CR>", "n", false, true).callback()
  assert(vim.fn.getline(3) == ":let g:should_not_run = 1" and not vim.g.should_not_run)
  assert(vim.fn.readfile(file)[2] == "two")
  vim.cmd("edit!")
end

local function check()
  assert(vim.v.errmsg == "", vim.v.errmsg)
  check_interface()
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
    if lang == "c" or lang == "rust" then
      check_gdb(adapter)
    end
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
    assert(
      vim.wait(20000, function()
        local client = vim.lsp.get_clients({ bufnr = buf, name = name })[1]
        return client and client.initialized and client:supports_method("textDocument/formatting", buf)
      end, 100),
      "Missing formatter for " .. name
    )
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
  for _, mode in ipairs({ "n", "i", "x" }) do
    for _, key in ipairs({ "<Left>", "<Right>", "<Up>", "<Down>" }) do
      assert(vim.fn.maparg(key, mode) == "<Nop>", mode .. key)
    end
  end
  print("Plugins, completion mappings, parsers, adapters and Bash/Lua/Nix formatting OK")
end
local ok, failure = pcall(check)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
