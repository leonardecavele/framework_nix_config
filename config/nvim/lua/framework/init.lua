local p = vim.g.framework_settings
vim.g.mapleader = " "
vim.opt.termguicolors = true
vim.opt.background = "light"
local palette = vim.g.framework_palette
require("catppuccin").setup({
  color_overrides = {
    latte = {
      text = palette.text,
      subtext0 = palette.textMuted,
      subtext1 = palette.textMuted,
      base = palette.surface,
      mantle = palette.surfaceAlt,
      crust = palette.sidebar,
      surface0 = palette.selection,
      surface1 = palette.line,
      surface2 = palette.disabled,
      overlay0 = palette.disabled,
      overlay1 = palette.textMuted,
      overlay2 = palette.textMuted,
      blue = palette.accentText,
      lavender = palette.link,
      rosewater = palette.clay,
      flamingo = palette.red,
      sky = palette.link,
      sapphire = palette.link,
      teal = palette.aqua,
      green = palette.success,
      red = palette.error,
      yellow = palette.warning,
      peach = palette.clay,
      mauve = palette.purple,
      pink = palette.plum,
      maroon = palette.red,
    },
  },
  flavour = "latte",
  transparent_background = p["neovim.transparent"],
  kitty = false,
  default_integrations = false,
  integrations = { blink_cmp = { enabled = true }, gitsigns = true, treesitter = true },
  custom_highlights = function(c)
    return {
      ColorColumn = { bg = palette.selection },
      LineNr = { fg = palette.textMuted },
      CursorLineNr = { fg = palette.accentText, bold = true },
      Visual = { fg = c.text, bg = palette.selection },
      CursorLine = { bg = palette.surfaceAlt },
      WinSeparator = { fg = palette.line },
      FloatBorder = { fg = palette.focus, bg = c.mantle },
      NormalNC = { link = "Normal" },
      NeoTreeNormal = { link = "Normal" },
      NeoTreeNormalNC = { link = "Normal" },
      NormalFloat = { fg = c.text, bg = c.mantle },
      Pmenu = { link = "NormalFloat" },
      PmenuSel = { fg = palette.onAccent, bg = palette.accent },
    }
  end,
})
vim.cmd.colorscheme("catppuccin")
vim.opt.colorcolumn = tostring(p["neovim.column"])
vim.opt.number = p["neovim.numbers"]
vim.opt.undofile = p["neovim.undo"]
vim.opt.signcolumn = "yes"
vim.opt.completeopt = { "menu", "menuone", "noselect" }
vim.opt.clipboard = "unnamedplus"
vim.opt.mouse = p["neovim.mouse"] and "a" or ""
vim.opt.tabstop = p["neovim.indent"]
vim.opt.shiftwidth = p["neovim.indent"]
vim.opt.expandtab = p["neovim.spaces"]

vim.api.nvim_create_autocmd("BufReadPost", {
  callback = function(event)
    if vim.bo[event.buf].buftype ~= "" or vim.wo.diff or vim.fn.line(".") ~= 1 then
      return
    end
    local pos = vim.api.nvim_buf_get_mark(event.buf, '"')
    if pos[1] > 0 and pos[1] <= vim.api.nvim_buf_line_count(event.buf) then
      vim.api.nvim_win_set_cursor(0, pos)
    end
  end,
})

vim.api.nvim_create_autocmd("FileType", {
  pattern = { "c", "cpp", "rust", "python", "lua", "sh", "nix", "toml", "json", "yaml" },
  callback = function(event)
    vim.treesitter.start(event.buf)
  end,
})

require("gitsigns").setup({ signs_staged_enable = p["neovim.staged"] })
local map = require("framework.keys")
for _, key in ipairs({ "<Left>", "<Right>", "<Up>", "<Down>" }) do
  vim.keymap.set({ "n", "i", "x" }, key, "<Nop>")
end
if vim.env.ZELLIJ then
  -- Allow ESC-prefixed Meta sequences to cross the multiplexer under load.
  vim.opt.ttimeoutlen = 300
  for key, direction in pairs({ h = "left", j = "down", k = "up", l = "right" }) do
    map("n", "focus" .. key, function()
      if vim.fn.winnr(key) ~= vim.fn.winnr() then
        vim.cmd.wincmd(key)
      else
        vim.system({ "zellij", "action", "move-focus", direction }, {}, function(result)
          if result.code ~= 0 then
            vim.schedule(function()
              vim.notify(result.stderr, vim.log.levels.WARN)
            end)
          end
        end)
      end
    end, { desc = "Windows: Focus window or Zellij pane " .. direction })
  end
end
map("n", "files", function()
  require("fzf-lua").files({ cwd = require("framework.project").root() })
end, { desc = "Search: Find files" })
map("n", "grep", function()
  require("fzf-lua").live_grep({ cwd = require("framework.project").root() })
end, { desc = "Search: Search project text" })
map("n", "buffers", "<cmd>FzfLua buffers<CR>", { desc = "Search: Find buffer" })
map("n", "symbols", "<cmd>FzfLua lsp_live_workspace_symbols<CR>", { desc = "Search: Find project symbol" })
vim.api.nvim_create_user_command("Shortcuts", function()
  require("framework.shortcuts")()
end, {})
vim.api.nvim_create_user_command("Settings", function(args)
  local argv = { "framework-config", "--embedded", "--section", "neovim" }
  if args.args == "keybindings" then
    argv[4] = "keybindings"
    vim.list_extend(argv, { "--app", "neovim" })
  elseif args.args ~= "" then
    return vim.notify("Use :Settings or :Settings keybindings", vim.log.levels.ERROR)
  end
  if args.bang then
    table.insert(argv, "--read-only")
  end
  require("framework.terminal").toggle("framework_settings", argv, vim.fn.expand("~"))
end, {
  nargs = "?",
  bang = true,
  complete = function()
    return { "keybindings" }
  end,
  desc = "Open Framework Settings",
})
vim.api.nvim_create_user_command("Actions", "FzfLua commands", {})
map("n", "shortcuts", "<cmd>Shortcuts<CR>", { desc = "Search: Search shortcuts" })
map("n", "actions", "<cmd>Actions<CR>", { desc = "Search: Find action or command" })
require("framework.lsp")
require("framework.debug")
if p["development.codex"] then
  require("framework.codex")
end
require("framework.workspace")
require("framework.buffers")
