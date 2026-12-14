local cmp = require("blink.cmp")
local automatic = true
cmp.setup({
  keymap = {
    preset = "default",
    ["<C-space>"] = false,
    ["<Up>"] = false,
    ["<Down>"] = false,
    ["<M-/>"] = { "show", "show_documentation", "hide_documentation" },
  },
  sources = { default = { "lsp", "path", "snippets", "buffer" } },
  fuzzy = { implementation = "lua", prebuilt_binaries = { download = false } },
  completion = {
    menu = {
      auto_show = function()
        return automatic
      end,
    },
    documentation = { auto_show = true },
  },
  signature = { enabled = true },
})
local capabilities = cmp.get_lsp_capabilities()
capabilities.workspace = capabilities.workspace or {}
capabilities.workspace.fileOperations = { willRename = true, didRename = true }
vim.lsp.config("*", {
  capabilities = capabilities,
  handlers = {
    ["textDocument/rename"] = function(err, edit, ctx)
      if err or not edit then
        return vim.notify(err and err.message or "No rename edits", vim.log.levels.WARN)
      end
      local client = vim.lsp.get_client_by_id(ctx.client_id)
      if client then
        require("framework.review").offer(edit, client.offset_encoding)
      end
    end,
    ["workspace/applyEdit"] = function(_, params, ctx)
      local client = vim.lsp.get_client_by_id(ctx.client_id)
      local ok = client
        and require("framework.review").offer(params.edit, client.offset_encoding, nil, nil, true)
      return { applied = ok or false }
    end,
  },
})
vim.lsp.config("clangd", { cmd = { "clangd", "--background-index" } })
vim.lsp.config("rust_analyzer", {
  settings = {
    ["rust-analyzer"] = {
      cargo = { sysrootSrc = vim.env.RUST_SRC_PATH },
      check = { command = "clippy" },
    },
  },
})
vim.lsp.config("nixd", { settings = { nixd = { formatting = { command = { "nixfmt" } } } } })
vim.lsp.config("lua_ls", {
  settings = {
    Lua = {
      runtime = { version = "LuaJIT" },
      diagnostics = { globals = { "vim" } },
      workspace = { checkThirdParty = false, library = { vim.env.VIMRUNTIME } },
    },
  },
})
vim.lsp.config("basedpyright", {
  before_init = function(_, config)
    -- Neovim already holds a reference to this settings table.
    config.settings.python = config.settings.python or {}
    config.settings.python.pythonPath = require("framework.python")(config.root_dir)
  end,
})
vim.lsp.enable({ "clangd", "rust_analyzer", "basedpyright", "ruff", "nixd", "lua_ls", "bashls" })

local map = vim.keymap.set
vim.api.nvim_create_user_command("CompletionToggle", function()
  automatic = not automatic
  if not automatic then
    cmp.hide()
  end
  vim.notify("Auto completion " .. (automatic and "on" or "off"))
end, {})
map("n", "<leader>tc", "<cmd>CompletionToggle<CR>", { desc = "blink.cmp: Toggle auto completion" })

vim.diagnostic.config({ virtual_text = true })
vim.api.nvim_create_user_command("DiagnosticToggle", function()
  local show = not vim.diagnostic.config().virtual_text
  vim.diagnostic.config({ virtual_text = show })
  vim.notify("Inline diagnostics " .. (show and "on" or "off"))
end, {})
map("n", "<leader>td", "<cmd>DiagnosticToggle<CR>", { desc = "Diagnostic: Toggle inline diagnostics" })
map("n", "<C-p>", function()
  vim.diagnostic.open_float({ scope = "line" })
end, { desc = "Diagnostic: Line diagnostics" })
map("n", "<F2>", "]d", { remap = true, desc = "Diagnostic: Next diagnostic" })
map("n", "<S-F2>", "[d", { remap = true, desc = "Diagnostic: Previous diagnostic" })
-- Kitty through Zellij 0.46 sends the traditional xterm function key numbers.
if vim.env.ZELLIJ then
  map("n", "<F14>", "[d", { remap = true, desc = "Diagnostic: Previous diagnostic (Shift+F2)" })
end

vim.api.nvim_create_user_command("PythonInfo", function()
  local python = require("framework.python")()
  local client = vim.lsp.get_clients({ bufnr = 0, name = "basedpyright" })[1]
  local hint = client and client.settings.python.pythonPath ~= python and " (restart BasedPyright)" or ""
  vim.api.nvim_echo({ { vim.fn.fnamemodify(python, ":~") .. hint } }, false, {})
end, {})
map("n", "<leader>pi", "<cmd>PythonInfo<CR>", { desc = "Python: Show Python interpreter" })

local preview
local function preview_definition()
  if preview and vim.api.nvim_win_is_valid(preview) then
    vim.api.nvim_win_close(preview, true)
    return
  end
  local win, buf = vim.api.nvim_get_current_win(), vim.api.nvim_get_current_buf()
  local position = vim.api.nvim_win_get_cursor(win)
  vim.lsp.buf.definition({
    on_list = function(list)
      if vim.api.nvim_get_current_win() ~= win or vim.api.nvim_get_current_buf() ~= buf then
        return
      end
      if not vim.deep_equal(position, vim.api.nvim_win_get_cursor(win)) or not list.items[1] then
        return
      end
      local _, float = vim.lsp.util.preview_location(list.items[1].user_data, { max_height = 18 })
      preview = float
    end,
  })
end

vim.api.nvim_create_autocmd("LspAttach", {
  callback = function(event)
    local function bind(key, action, desc)
      map("n", key, action, { buffer = event.buf, desc = "LSP: " .. desc })
    end
    bind("gd", vim.lsp.buf.definition, "Go to definition")
    bind("<M-f>", preview_definition, "Toggle definition preview")
    bind("<leader>pd", preview_definition, "Toggle definition preview")
    bind("gD", vim.lsp.buf.declaration, "Go to declaration")
    bind("<leader>rn", vim.lsp.buf.rename, "Rename symbol across project")
    bind("<S-F6>", vim.lsp.buf.rename, "Rename symbol")
    bind("<M-F7>", vim.lsp.buf.references, "Find usages")
    if vim.env.ZELLIJ then
      bind("<F18>", vim.lsp.buf.rename, "Rename symbol (Shift+F6)")
      bind("<F55>", vim.lsp.buf.references, "Find usages (Alt+F7)")
    end
    for _, key in ipairs({ "<leader>ca", "<M-CR>", "gra" }) do
      map({ "n", "x" }, key, function()
        require("framework.actions").select()
      end, { buffer = event.buf, desc = "LSP: Code actions and quick fixes" })
    end
    map({ "n", "x" }, "<leader>cr", function()
      require("framework.actions").select({ "refactor" })
    end, { buffer = event.buf, desc = "LSP: Refactor selection" })
    bind("<leader>ci", function()
      require("framework.actions").select({ "source.organizeImports", "source.fixAll" })
    end, "Organize imports or fix all")
    bind("<leader>fm", function()
      vim.lsp.buf.format({
        timeout_ms = 5000,
        filter = function(client)
          return vim.bo.filetype ~= "python" or client.name == "ruff"
        end,
      })
    end, "Format buffer")
  end,
})
