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
print("Settings commands and unsaved buffer OK")
vim.cmd("qa!")
