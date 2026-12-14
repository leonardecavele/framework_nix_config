-- Run separately where tracing child processes is permitted.
local function check()
  local api, dap = vim.api, require("dap")
  local file = api.nvim_buf_get_name(0)
  local line = assert(({ c = 7, cpp = 7, rust = 11, python = 5 })[vim.bo.filetype])
  local exit_code
  dap.listeners.after.event_exited.test = function(_, event)
    exit_code = event.exitCode
  end
  api.nvim_win_set_cursor(0, { line, 0 })
  dap.set_breakpoint()
  vim.cmd.TestDebug()
  assert(
    vim.wait(160000, function()
      return dap.session() and dap.session().current_frame
    end),
    "Test breakpoint not reached"
  )
  local frame = dap.session().current_frame
  assert(frame.source.path == file and frame.line == line, vim.inspect(frame))
  dap.continue()
  assert(
    vim.wait(30000, function()
      return not dap.session()
    end),
    "Test session did not end"
  )
  if vim.bo.filetype == "python" or exit_code ~= nil then
    assert(exit_code == 0, "Test exited with " .. tostring(exit_code))
  end
  print("TestDebug reached " .. file .. " at line " .. line .. " and resumed")
end
local ok, failure = xpcall(check, debug.traceback)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
