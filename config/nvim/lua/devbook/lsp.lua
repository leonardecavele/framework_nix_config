local cmp = require("blink.cmp")
cmp.setup({
  keymap = {
    preset = "default",
    ["<C-space>"] = false,
    ["<M-/>"] = { "show", "show_documentation", "hide_documentation" },
  },
  sources = { default = { "lsp", "path", "snippets", "buffer" } },
  fuzzy = { implementation = "lua", prebuilt_binaries = { download = false } },
  completion = { documentation = { auto_show = true } },
  signature = { enabled = true },
})
vim.lsp.config("*", { capabilities = cmp.get_lsp_capabilities() })
vim.lsp.config("clangd", { cmd = { "clangd", "--background-index" } })
vim.lsp.config("rust_analyzer", { settings = { ["rust-analyzer"] = {
  cargo = { sysrootSrc = vim.env.RUST_SRC_PATH },
  check = { command = "clippy" },
} } })
vim.lsp.config("nixd", { settings = { nixd = { formatting = { command = { "nixfmt" } } } } })
vim.lsp.config("lua_ls", { settings = { Lua = {
  runtime = { version = "LuaJIT" }, diagnostics = { globals = { "vim" } },
  workspace = { checkThirdParty = false, library = { vim.env.VIMRUNTIME } },
} } })
vim.lsp.config("basedpyright", {
  before_init = function(_, config)
    -- Neovim already holds a reference to this settings table.
    config.settings.python = config.settings.python or {}
    config.settings.python.pythonPath = require("devbook.python")(config.root_dir)
  end,
})
vim.lsp.enable({ "clangd", "rust_analyzer", "basedpyright", "ruff", "nixd", "lua_ls", "bashls" })

local map = vim.keymap.set
vim.api.nvim_create_autocmd("LspAttach", {
  callback = function(event)
    local function bind(key, action, desc)
      map("n", key, action, { buffer = event.buf, desc = desc })
    end
    bind("gd", vim.lsp.buf.definition, "Go to definition")
    bind("gD", vim.lsp.buf.declaration, "Go to declaration")
    bind("<leader>rn", vim.lsp.buf.rename, "Rename symbol across project")
    bind("<leader>ca", vim.lsp.buf.code_action, "Code actions")
    bind("<leader>fm", function()
      vim.lsp.buf.format({ timeout_ms = 5000, filter = function(client)
        return vim.bo.filetype ~= "python" or client.name == "ruff"
      end })
    end, "Format buffer")
  end,
})
