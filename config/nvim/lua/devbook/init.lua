vim.g.mapleader = " "
vim.opt.termguicolors = true
vim.opt.background = "light"
vim.cmd.colorscheme("default")
vim.api.nvim_set_hl(0, "Normal", { fg = "#23272b", bg = "NONE" })
vim.api.nvim_set_hl(0, "NormalNC", { link = "Normal" })
vim.api.nvim_set_hl(0, "NormalFloat", { fg = "#23272b", bg = "#edf0f3" })
vim.api.nvim_set_hl(0, "Pmenu", { link = "NormalFloat" })
vim.api.nvim_set_hl(0, "PmenuSel", { fg = "#ffffff", bg = "#38556e" })
vim.opt.number = true
vim.opt.undofile = true
vim.opt.signcolumn = "yes"
vim.opt.completeopt = { "menu", "menuone", "noselect" }
vim.opt.clipboard = "unnamedplus"

vim.api.nvim_create_autocmd("FileType", {
  pattern = { "c", "cpp", "rust", "python", "lua", "sh", "nix", "toml", "json", "yaml" },
  callback = function(event)
    vim.treesitter.start(event.buf)
  end,
})

require("gitsigns").setup({ signs_staged_enable = false })
local map = vim.keymap.set
map("n", "<leader>ff", "<cmd>FzfLua files<CR>", { desc = "Find files" })
map("n", "<leader>fg", "<cmd>FzfLua live_grep<CR>", { desc = "Search project text" })
map("n", "<leader>fb", "<cmd>FzfLua buffers<CR>", { desc = "Find buffer" })
map("n", "<leader>fs", "<cmd>FzfLua lsp_live_workspace_symbols<CR>", { desc = "Find project symbol" })
require("devbook.lsp")
require("devbook.debug")
