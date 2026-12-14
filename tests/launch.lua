-- Exercise the picker, workspace variables, a process task and job control.
local function check()
  local api, fn, runner = vim.api, vim.fn, require("framework.run")
  local root = fn.tempname()
  fn.mkdir(root .. "/.vscode", "p")
  fn.mkdir(root .. "/src")
  vim.env.FRAMEWORK_SAMPLE = "value with spaces"
  fn.writefile(
    { "import os, sys", "print(os.getcwd(), sys.argv[1], os.environ['SAMPLE'])" },
    root .. "/src/run.py"
  )
  local config = {
    type = "debugpy",
    request = "launch",
    name = "Fixture",
    program = "${file}",
    args = { "${fileBasenameNoExtension}" },
    cwd = "${workspaceFolder}/src",
    env = { SAMPLE = "${env:FRAMEWORK_SAMPLE}" },
    preLaunchTask = "prepare",
  }
  local task = { type = "process", label = "prepare", command = "touch", args = { "ready" } }
  fn.writefile({ vim.json.encode({ configurations = { config } }) }, root .. "/.vscode/launch.json")
  fn.writefile({ vim.json.encode({ tasks = { task } }) }, root .. "/.vscode/tasks.json")
  vim.cmd.edit(root .. "/src/run.py")
  local empty = runner.resolve({ type = "gdb", env = vim.empty_dict() }, root, api.nvim_buf_get_name(0))
  assert(empty.env == nil, "Empty launch environment must be omitted")
  local select = vim.ui.select
  vim.ui.select = function(items, _, cb)
    assert(items[1].name == "Fixture", "Launch configuration missing")
    cb(items[1])
  end
  vim.cmd.RunProject()
  vim.ui.select = select
  assert(
    vim.wait(10000, function()
      return runner.status == "exit 0"
        and table
          .concat(api.nvim_buf_get_lines(runner.buf, 0, -1, false))
          :find(root .. "/src run value with spaces", 1, true)
    end),
    runner.status
  )
  assert(fn.filereadable(root .. "/ready") == 1)
  vim.cmd.RunPanel()
  vim.g.framework_settings = vim.tbl_extend("force", vim.g.framework_settings, { ["neovim.run"] = 7 })
  runner.launch({ program = "sleep", args = { "90" }, cwd = root })
  assert(api.nvim_win_get_height(fn.bufwinid(runner.buf)) == 7, "Initial Run panel ignores settings")
  local job = assert(runner.job)
  vim.cmd.RunRestart()
  assert(vim.wait(5000, function()
    return runner.job ~= nil and runner.job ~= job
  end))
  vim.cmd.RunStop()
  assert(vim.wait(5000, function()
    return not runner.job and runner.status ~= "exit 0"
  end))
  vim.cmd.RunPanel()
  runner.launch({ program = "true", args = {}, cwd = root }, { argv = { "false" }, cwd = root })
  assert(vim.wait(5000, function()
    return not runner.job and runner.status == "exit 1"
  end))
  vim.cmd.RunPanel()
  local source, windows = api.nvim_get_current_buf(), #api.nvim_list_wins()
  runner.launch({ program = root .. "/missing", args = {}, cwd = root })
  assert(runner.status == "launch failed" and not runner.buf and not runner.job)
  assert(
    #api.nvim_list_wins() == windows and api.nvim_get_current_buf() == source,
    "Failed launch leaked a split"
  )
  api.nvim_set_current_line("unsaved")
  runner.launch({ program = "true", args = {}, cwd = root })
  assert(vim.wait(5000, function()
    return runner.status == "exit 0"
  end))
  assert(api.nvim_buf_is_valid(source) and vim.bo[source].modified)
  assert(vim.v.errmsg == "", vim.v.errmsg)
  print("Run: launch.json, process tasks, arguments, environment, restart, stop and build failure OK")
end
local ok, failure = xpcall(check, debug.traceback)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
