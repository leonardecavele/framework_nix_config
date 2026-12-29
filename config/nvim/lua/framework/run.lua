local api, project = vim.api, require("framework.project")
local M = {}

local function expand(value, vars)
  if type(value) == "table" then
    return vim.tbl_map(function(v)
      return expand(v, vars)
    end, value)
  end
  if type(value) ~= "string" then
    return value
  end
  return (
    value:gsub("%$%{(.-)%}", function(key)
      local var = key:match("^env:(.+)$")
      return assert(var and vim.env[var] or vars[key], "Unknown launch variable: " .. key)
    end)
  )
end

function M.resolve(config, root, file)
  local vars = {
    workspaceFolder = root,
    file = file,
    fileDirname = vim.fs.dirname(file),
    fileBasename = vim.fs.basename(file),
    fileBasenameNoExtension = vim.fn.fnamemodify(file, ":t:r"),
  }
  local cfg = expand(config, vars)
  cfg.cwd = cfg.cwd or root
  if not vim.startswith(cfg.cwd, "/") then
    cfg.cwd = vim.fs.joinpath(root, cfg.cwd)
  end
  if cfg.program and not vim.startswith(cfg.program, "/") then
    cfg.program = vim.fs.joinpath(cfg.cwd, cfg.program)
  end
  cfg.args = cfg.args or {}
  assert(vim.islist(cfg.args), "Use a JSON array for args")
  if cfg.env and not next(cfg.env) then
    cfg.env = nil
  end
  local build
  if cfg.preLaunchTask then
    local json = table.concat(vim.fn.readfile(root .. "/.vscode/tasks.json"), "\n")
    local tasks = vim.json.decode(json, { skip_comments = true })
    for _, task in ipairs(tasks.tasks) do
      if task.label == cfg.preLaunchTask then
        assert(
          task.type == "process" and type(task.command) == "string" and not task.dependsOn,
          "Only standalone VS Code process tasks are supported"
        )
        local resolved = expand(task, vars)
        local opts = resolved.options or {}
        if opts.cwd and not vim.startswith(opts.cwd, "/") then
          opts.cwd = vim.fs.joinpath(root, opts.cwd)
        end
        local argv = vim.list_extend({ resolved.command }, resolved.args or {})
        build = { argv = argv, cwd = opts.cwd or root, env = opts.env }
      end
    end
    assert(build, "Missing process task: " .. cfg.preLaunchTask)
    cfg.preLaunchTask = nil
  end
  if cfg.type == "debugpy" then
    cfg.type = "python"
  end
  if cfg.type == "python" then
    cfg.pythonPath = cfg.pythonPath or cfg.python or require("framework.python")(root)
    cfg.console = cfg.console or "internalConsole"
  end
  return cfg, build
end

function M.argv(cfg)
  local argv = {}
  if cfg.type == "go" and cfg.mode ~= "exec" then
    assert(cfg.mode == "debug" or cfg.mode == nil, "Run supports Go debug and exec modes")
    vim.list_extend(argv, { "go", "run" })
  elseif cfg.type == "python" then
    table.insert(argv, cfg.pythonPath)
    if cfg.module then
      vim.list_extend(argv, { "-m", cfg.module })
    end
  end
  if not cfg.module then
    argv[#argv + 1] = assert(cfg.program, "Missing launch program")
  end
  return vim.list_extend(argv, cfg.args)
end

function M.panel()
  if not M.buf or not api.nvim_buf_is_valid(M.buf) then
    return vim.notify("No run output yet")
  end
  local win = vim.fn.bufwinid(M.buf)
  if win > 0 then
    return api.nvim_win_hide(win)
  end
  vim.cmd("botright sbuffer " .. M.buf)
  api.nvim_win_set_height(0, vim.g.framework_settings["neovim.run"])
  vim.wo.winbar = "Run | " .. M.status
end

local function status(text)
  M.status = text
  if not M.buf or not api.nvim_buf_is_valid(M.buf) then
    return
  end
  for _, win in ipairs(vim.fn.win_findbuf(M.buf)) do
    vim.wo[win].winbar = "Run | " .. text
  end
end

local function start(argv, opts, stage, next_step)
  if M.job then
    return vim.notify("Stop the current program first", vim.log.levels.WARN)
  end
  if M.buf and api.nvim_buf_is_valid(M.buf) and vim.bo[M.buf].buftype == "terminal" then
    api.nvim_buf_delete(M.buf, {})
  end
  vim.cmd("botright new")
  api.nvim_win_set_height(0, vim.g.framework_settings["neovim.run"])
  M.buf = api.nvim_get_current_buf()
  vim.b.framework_panel, vim.bo.bufhidden = "run", "hide"
  status(stage)
  local ok, id = pcall(vim.fn.jobstart, argv, {
    cwd = opts.cwd,
    env = opts.env,
    term = true,
    on_exit = vim.schedule_wrap(function(job, code)
      if job ~= M.job then
        return
      end
      -- A task can handle the stop signal and still return success.
      local request = M.request
      M.job, M.request = nil, nil
      status(request and "stopped" or "exit " .. code)
      if request == "restart" then
        M.current()
      elseif not request and code == 0 and next_step then
        project.source()
        next_step()
      end
    end),
  })
  if ok and id > 0 then
    M.job = id
  else
    local failed = M.buf
    M.buf = nil
    M.status = "launch failed"
    if not vim.bo[failed].modified then
      api.nvim_buf_delete(failed, {})
    end
    vim.notify("Cannot start " .. argv[1] .. " in " .. opts.cwd, vim.log.levels.WARN)
  end
end

function M.launch(cfg, build, debug)
  if M.job then
    return vim.notify("Stop the current program first", vim.log.levels.WARN)
  end
  local function execute()
    if debug then
      require("dap").run(cfg)
    else
      start(M.argv(cfg), cfg, "running")
    end
  end
  local function run()
    if build then
      start(build.argv, build, "building", execute)
    else
      execute()
    end
  end
  M.current = run
  if not debug then
    M.last = run
  end
  run()
end

function M.stop(restart)
  if M.job then
    M.request = restart and "restart" or "stop"
    vim.fn.jobstop(M.job)
  elseif restart and M.last then
    M.last()
  end
end

function M.choose(debug)
  project.source()
  local file, ft = api.nvim_buf_get_name(0), vim.bo.filetype
  local root = project.root()
  for parent in vim.fs.parents(file) do
    if vim.fn.filereadable(parent .. "/.vscode/launch.json") == 1 then
      root = parent
      break
    end
    if vim.uv.fs_stat(parent .. "/.git") then
      break
    end
  end
  local loaded, configs = pcall(require("dap.ext.vscode").getconfigs, root .. "/.vscode/launch.json")
  if not loaded then
    return vim.notify(tostring(configs), vim.log.levels.ERROR)
  end
  local options = vim.tbl_filter(function(c)
    return c.request == "launch"
      and vim.list_contains({ "gdb", "rust-gdb", "python", "debugpy", "go" }, c.type)
  end, configs)
  if not debug then
    vim.list_extend(options, require("framework.web").scripts(file))
  end
  if ft == "go" then
    table.insert(options, {
      name = "Current Go package",
      type = "go",
      request = "launch",
      mode = "debug",
      program = vim.fs.dirname(file),
      cwd = vim.fs.dirname(file),
    })
  elseif ft == "python" then
    table.insert(
      options,
      { name = "Current Python file", type = "python", request = "launch", program = file }
    )
  elseif vim.list_contains({ "c", "cpp", "rust" }, ft) then
    local adapter = ft == "rust" and "rust-gdb" or "gdb"
    table.insert(options, { name = "Choose executable", type = adapter, request = "launch" })
  end
  if #options == 0 then
    return vim.notify("Open a supported file or create .vscode/launch.json")
  end
  vim.ui.select(options, {
    prompt = debug and "Debug" or "Run",
    format_item = function(c)
      return c.name
    end,
  }, function(choice)
    if not choice then
      return
    end
    if not choice.program and not choice.module then
      choice.program = vim.fn.input("Executable: ", root .. "/", "file")
      if choice.program == "" or vim.fn.isdirectory(choice.program) == 1 then
        return
      end
    end
    local ok, cfg, build = pcall(M.resolve, choice, root, file)
    if not ok then
      return vim.notify(tostring(cfg), vim.log.levels.ERROR)
    end
    M.launch(cfg, build, debug)
  end)
end
return M
