local preferences = vim.g.framework_settings
-- Zellij encodes modified function keys as xterm function numbers.
local function alias(key)
  if not vim.env.ZELLIJ then
    return
  end
  local modifier, number = key:match("^<([SM])%-F(%d+)>$")
  if modifier then
    return "<F" .. (tonumber(number) + (modifier == "S" and 12 or 48)) .. ">"
  end
end

return function(mode, name, action, options)
  for _, key in ipairs(preferences["keybindings.neovim." .. name]) do
    -- Never intercept leader sequences while typing into a terminal.
    if mode ~= "t" or key:match("^<[CMS]%-") then
      vim.keymap.set(mode, key, action, options)
      local extra = alias(key)
      if extra then
        vim.keymap.set(mode, extra, action, options)
      end
    end
  end
end
