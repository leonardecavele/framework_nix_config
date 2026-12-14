-- These built-ins do not appear in nvim_get_keymap().
local native = {
  n = {
    ["<C-w>q"] = "Close window",
    ["<C-w>h/j/k/l"] = "Move between windows",
    ["<C-o>"] = "Jump back",
    ["<C-i>"] = "Jump forward",
    ["<C-f>"] = "Page down",
    ["<C-b>"] = "Page up",
    ["<C-v>"] = "Start visual block",
    ["yy"] = "Copy line to clipboard",
    ["p"] = "Paste after cursor",
    ["K"] = "Keyword or LSP documentation",
  },
  x = { y = "Copy selection to clipboard" },
  i = { ["<Esc>"] = "Normal mode" },
  t = { ["<C-\\><C-n>"] = "Terminal to normal mode" },
}

return function()
  local lines = {
    "n  Settings    :Settings [keybindings]   Open preferences or Neovim shortcuts",
    "n  Project     Enter/l/h             Open or collapse in tree, double click to open",
    "n  Project     a/A/r/m/c/d           Add file/directory, rename, move, copy, confirm deletion",
    "n  Project     s/S/H/R               Vertical/horizontal split, hidden files, refresh",
    "n  Buffers     Left/Middle click     Select file / close clean file",
    "n  Review      Enter/q               Apply to buffers / cancel diff",
    "x  Codex       :CodexPreview a       Review literal replacement from register a",
    "nx Replace     r/R                   Review selected matches / all in quickfix",
    "n  Tests       Enter/]e/q            Source location / next / hide output",
    "n  Structure   Enter/double click    Jump to symbol or diagnostic in tool window",
    "t  Git         Space/Enter/c/?       Stage file / select hunk or lines / commit / Lazygit help",
  }
  for _, mode in ipairs({ "n", "i", "x", "t", "o", "c" }) do
    local keys = {}
    local function add(lhs, group, desc)
      local key = lhs:gsub("^ ", "<Space>")
      keys[key] = ("%s  %-10s  %-20s  %s"):format(mode, group, key, desc)
    end
    for lhs, desc in pairs(native[mode] or {}) do
      add(lhs, "Vim", desc)
    end
    local function mappings(list, scope)
      for _, m in ipairs(list) do
        if not m.lhs:match("^<Plug>") and m.rhs ~= "<Nop>" then
          local category, action = (m.desc or ""):match("^(%S+): (.+)")
          add(m.lhs, category or scope, action or m.desc or m.rhs or "Lua mapping")
        end
      end
    end
    mappings(vim.api.nvim_get_keymap(mode), "Global")
    mappings(vim.api.nvim_buf_get_keymap(0, mode), "Buffer")
    vim.list_extend(lines, vim.tbl_values(keys))
  end
  table.sort(lines)
  require("fzf-lua").fzf_exec(lines, {
    prompt = "Shortcuts> ",
    header = "Mode · Category · Key · Action",
    actions = { default = function() end },
  })
end
