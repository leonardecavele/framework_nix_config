-- Exercise the picker, workspace variables, a process task and job control.
local function check_web()
  local fn, web = vim.fn, require("framework.web")
  local outer = fn.tempname()
  local repo = outer .. "/inner"
  fn.mkdir(repo .. "/.git", "p")
  fn.mkdir(repo .. "/src")
  fn.mkdir(outer .. "/node_modules/.bin", "p")
  fn.writefile({ '{"scripts":{"other":"true"}}' }, outer .. "/package.json")
  local prettier = outer .. "/node_modules/formatter"
  fn.writefile(
    { "#!" .. fn.exepath("sh"), 'test "$1" = "--stdin-filepath" || exit 1', "echo formatted" },
    prettier
  )
  fn.setfperm(prettier, "rwx------")
  assert(vim.uv.fs_symlink("../formatter", outer .. "/node_modules/.bin/prettier"))
  local file = repo .. "/src/source.txt"
  fn.writefile({ "original" }, file)
  vim.cmd.edit(file)
  assert(#web.scripts(file) == 0 and not web.prettier(), "Used tooling outside the Git repository")
  fn.writefile({ '{"scripts":["other"]}' }, repo .. "/package.json")
  assert(#web.scripts(file) == 0, "Invalid scripts should not break the Run picker")
  assert(fn.rename(outer .. "/node_modules", repo .. "/node_modules") == 0)
  assert(web.prettier() and fn.getline(1) == "formatted", "Project-local formatter missed")
  assert(fn.readfile(file)[1] == "original")
  vim.cmd("edit!")
end

local function check()
  check_web()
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
  -- A cancelled build that exits cleanly must not start a program or debugger.
  runner.launch({ program = "touch", args = { "unexpected" }, cwd = root }, {
    argv = { "sh", "-c", "trap 'exit 0' HUP TERM; touch waiting; while :; do sleep 0.05; done" },
    cwd = root,
  })
  assert(vim.wait(5000, function()
    return fn.filereadable(root .. "/waiting") == 1
  end))
  vim.cmd.RunStop()
  assert(vim.wait(5000, function()
    return not runner.job
  end))
  assert(runner.status == "stopped" and fn.filereadable(root .. "/unexpected") == 0)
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
