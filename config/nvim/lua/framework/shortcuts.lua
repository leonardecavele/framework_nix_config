-- These built-ins do not appear in nvim_get_keymap().
local native = vim.json.decode(table.concat(vim.fn.readfile(vim.g.framework_native_keys)))
native.n = vim.tbl_extend("force", native.n, {
  ["<C-w>q"] = "Close window",
  ["<C-w>h/j/k/l"] = "Move between windows",
})
native.t = { ["<C-\\><C-n>"] = "Terminal to normal mode" }

return function()
  local lines = {
    "n  Settings    :Settings[!] [keybindings]   Preferences or shortcuts (! read only)",
    "n  Project     Enter/l/h             Open or collapse in tree, double click to open",
    "n  Project     a/A/r/m/c/d           Add file/directory, rename, move, copy, confirm deletion",
    "n  Project     s/S/H/R               Vertical/horizontal split, hidden files, refresh",
    "n  Buffers     Left/Middle click     Select file / close clean file",
    "n  Review      Enter/q               Apply to buffers / cancel diff",
    "nx Replace     r/R                   Review selected matches / all in quickfix",
    "n  Tests       Enter/]e/q            Source location / next / hide output",
    "n  Structure   Enter/double click    Jump to symbol or diagnostic in tool window",
    "t  Git         Space/Enter/c/?       Stage file / select hunk or lines / commit / Lazygit help",
  }
  if vim.fn.exists(":CodexPreview") == 2 then
    table.insert(lines, "x  Codex       :CodexPreview a       Review literal replacement from register a")
  end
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
