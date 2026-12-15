-- Run against the installed package with a disposable HOME and an explicit clone.
local api = vim.api
local source = api.nvim_get_current_buf()
api.nvim_buf_set_lines(source, 0, -1, false, { "unsaved source" })
vim.o.columns, vim.o.lines = 110, 36
for command, marker in pairs({ Settings = "Column guide", ["Settings keybindings"] = "Toggle file tree" }) do
  vim.cmd(command)
  local panel = api.nvim_get_current_buf()
  assert(vim.bo[panel].buftype == "terminal" and vim.b[panel].framework_panel == "framework_settings")
  local function output()
    return table.concat(api.nvim_buf_get_lines(panel, 0, -1, false), "\n")
  end
  assert(
    vim.wait(15000, function()
      return output():find(marker, 1, true) ~= nil
    end),
    "Settings did not open the requested section: " .. output()
  )
  api.nvim_chan_send(vim.b[panel].terminal_job_id, "q")
  assert(
    vim.wait(10000, function()
      return not api.nvim_buf_is_valid(panel)
    end),
    "Settings did not close cleanly"
  )
  assert(api.nvim_get_current_buf() == source and vim.bo[source].modified)
end
local path = vim.env.FRAMEWORK_SETTINGS_REPO .. "/settings/preferences.json"
local saved = vim.fn.readfile(path, "b")
vim.cmd("Settings")
local writable = api.nvim_get_current_buf()
vim.cmd("Settings")
assert(api.nvim_get_current_buf() == source)
vim.cmd("Settings! keybindings")
local panel = api.nvim_get_current_buf()
assert(panel ~= writable, "Consultation reused a writable terminal")
local function shows(pattern)
  return vim.wait(12000, function()
    return table.concat(api.nvim_buf_get_lines(panel, 0, -1, false), "\n"):find(pattern) ~= nil
  end)
end
assert(shows("Read only") and shows("Toggle file tree"))
-- Textual dispatches focus changes between input events.
api.nvim_chan_send(vim.bo[panel].channel, "/")
assert(shows("Keybindings%s+/%s+%d"))
api.nvim_chan_send(vim.bo[panel].channel, "rename")
-- The input and result list can repaint before the breadcrumb switches to Search.
assert(shows("Search%s+/%s+%d+ +rename%s"), "Search did not finish rendering")
assert(shows("keybindings%.neovim%.rename") and shows("Default") and shows("Saved"))
api.nvim_chan_send(vim.bo[panel].channel, "\027")
assert(shows("Keybindings%s+/%s+%d+ +/%s+Find any setting"), "Escape did not leave search")
for _, buf in ipairs({ panel, writable }) do
  api.nvim_chan_send(vim.bo[buf].channel, "q")
  assert(vim.wait(10000, function()
    return not api.nvim_buf_is_valid(buf)
  end))
end
assert(vim.deep_equal(saved, vim.fn.readfile(path, "b")))
assert(api.nvim_get_current_buf() == source and vim.bo[source].modified)
print("Settings commands, read-only search and unsaved buffer OK")
vim.cmd("qa!")
