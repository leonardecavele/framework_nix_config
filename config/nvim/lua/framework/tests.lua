-- Run the project's own test commands. Keep stdout, stderr and locations together.
local api, project = vim.api, require("framework.project")
local M = {}

local function jump(next_error)
  local lines = api.nvim_buf_get_lines(M.buf, 0, -1, false)
  local i = vim.fn.line(".")
  for offset = next_error and 1 or 0, #lines do
    local n = (i + offset - 1) % #lines + 1
    local line = lines[n]
    local path, row = line:match("([%w_./+-]+%.%w+):(%d+)")
    if path and not vim.startswith(path, "/") then
      path = M.root .. "/" .. path
    end
    if not path or vim.fn.filereadable(path) == 0 then
      local name = line:match("Test%s+#%d+:%s+(.-)%.%.+%*%*%*")
      local test = name and M.ctest[vim.trim(name)]
      if test then
        path, row = test.file, test.line
      end
    end
    if path and vim.fn.filereadable(path) == 1 then
      api.nvim_win_set_cursor(0, { n, 0 })
      project.source()
      vim.cmd.edit(vim.fn.fnameescape(path))
      api.nvim_win_set_cursor(0, { math.min(tonumber(row), api.nvim_buf_line_count(0)), 0 })
      return
    end
  end
  vim.notify("No source location in test output")
end

function M.toggle()
  if not M.buf or not api.nvim_buf_is_valid(M.buf) then
    return vim.notify("No test results yet")
  end
  local win = vim.fn.bufwinid(M.buf)
  if win > 0 then
    return api.nvim_win_hide(win)
  end
  vim.cmd("botright sbuffer " .. M.buf)
  api.nvim_win_set_height(0, vim.g.framework_settings["neovim.tests"])
  vim.wo.winbar = "Tests | Enter jump | ]e next location | q hide"
end

local function output(lines)
  if not api.nvim_buf_is_valid(M.buf) then
    return
  end
  vim.bo[M.buf].modifiable = true
  api.nvim_buf_set_lines(M.buf, 0, -1, false, lines)
  vim.bo[M.buf].modifiable = false
end

local function run(ctx, argv, on_success)
  if vim.fn.executable(argv[1]) ~= 1 then
    return vim.notify("Missing test command in project environment: " .. argv[1], vim.log.levels.WARN)
  end
  if not M.buf or not api.nvim_buf_is_valid(M.buf) then
    M.buf = api.nvim_create_buf(false, true)
    vim.b[M.buf].framework_panel = "tests"
    vim.bo[M.buf].bufhidden = "hide"
    vim.keymap.set("n", "<CR>", function()
      jump(false)
    end, { buffer = M.buf, desc = "Tests: Jump to source" })
    vim.keymap.set("n", "]e", function()
      jump(true)
    end, { buffer = M.buf, desc = "Tests: Next location" })
    vim.keymap.set("n", "q", M.toggle, { buffer = M.buf, desc = "Tests: Hide results" })
  end
  if vim.fn.bufwinid(M.buf) < 0 then
    M.toggle()
  end
  local heading = table.concat(argv, " ")
  output({ "Running | " .. heading })
  M.root, M.ctest, M.code = ctx.root, ctx.ctest, nil
  M.job = vim.system(
    argv,
    { cwd = M.root, text = true },
    vim.schedule_wrap(function(res)
      M.code, M.job = res.code, nil
      local lines = { "Exit " .. res.code .. " | " .. heading }
      -- libtest exits zero even if a custom module path filtered out every test.
      if
        ctx.exact
        and res.code == 0
        and res.stdout:find("running 0 tests")
        and not res.stdout:match("running [1-9]")
      then
        table.insert(lines, 1, "No Rust tests matched. Use :TestSuite to check custom module paths.")
        vim.notify(lines[1], vim.log.levels.WARN)
      end
      vim.list_extend(lines, vim.split(res.stdout .. "\n" .. res.stderr, "\n", { plain = true }))
      output(lines)
      if res.code == 0 and on_success then
        on_success(res.stdout)
      end
    end)
  )
end

local function debug(kind, program, args, cwd, extra)
  project.source()
  require("dap").run(vim.tbl_extend("force", {
    name = "Debug test",
    type = kind,
    request = "launch",
    program = program,
    args = args,
    cwd = cwd,
  }, extra or {}))
end

local function names(lang)
  local pattern = ({ go = "(function_declaration) @fn", rust = "(function_item) @fn" })[lang]
    or "(function_definition) @fn"
  local query = vim.treesitter.query.parse(lang, pattern)
  local tree = vim.treesitter.get_parser(0, lang):parse()[1]
  local found, nearest = {}, nil
  for _, node in query:iter_captures(tree:root(), 0) do
    local name = vim.treesitter.get_node_text(node:field("name")[1], 0)
    local test = (lang == "python" and vim.startswith(name, "test"))
      or (lang == "go" and name:match("^Test[^a-z]"))
    if lang == "rust" then
      local attr = node:prev_named_sibling()
      while attr and attr:type() == "attribute_item" do
        if vim.treesitter.get_node_text(attr, 0):match("test%s*[%](]") then
          test = true
        end
        attr = attr:prev_named_sibling()
      end
    end
    if test then
      local parent = node:parent()
      while parent do
        if parent:type() == "class_definition" or parent:type() == "mod_item" then
          name = vim.treesitter.get_node_text(parent:field("name")[1], 0) .. "::" .. name
        end
        parent = parent:parent()
      end
      table.insert(found, name)
      if node:start() < vim.fn.line(".") then
        nearest = name
      end
    end
  end
  assert(found[1], "No test function found in this file")
  return found, nearest or found[1]
end

local function go(ctx, scope, file)
  if scope == "Suite" then
    return run(ctx, { "go", "test", "./..." })
  end
  assert(file:match("_test%.go$"), "Open a Go test file first")
  local all, nearest = names("go")
  ctx.root = vim.fs.dirname(file)
  local filter = "^(" .. (scope == "File" and table.concat(all, "|") or nearest) .. ")$"
  if scope == "Debug" then
    return debug("go", ctx.root, { "-test.run", filter }, ctx.root, { mode = "test" })
  end
  run(ctx, { "go", "test", "-run", filter, "." })
end

local function python(ctx, scope, file)
  local interpreter = require("framework.python")(ctx.root)
  local args = { "--tb=short", "--color=no" }
  if scope ~= "Suite" then
    if scope ~= "File" then
      file = file .. "::" .. select(2, names("python"))
    end
    table.insert(args, file)
  end
  if scope == "Debug" then
    debug(
      "python",
      nil,
      args,
      ctx.root,
      { module = "pytest", pythonPath = interpreter, console = "internalConsole" }
    )
  else
    run(ctx, vim.list_extend({ interpreter, "-m", "pytest" }, args))
  end
end

local function rust(ctx, scope, file)
  local argv = { "cargo", "test" }
  if scope == "Suite" then
    return run(ctx, argv)
  end
  local all, nearest = names("rust")
  local relative = vim.fs.relpath(ctx.root, file)
  local integration = relative:match("^tests/([^/]+)%.rs$")
  local prefix = ""
  if integration then
    vim.list_extend(argv, { "--test", integration })
  else
    assert(relative:match("^src/"), "Use :TestSuite for a custom Cargo target")
    local mod = relative:sub(5, -4):gsub("/mod$", ""):gsub("/", "::")
    if mod ~= "lib" and mod ~= "main" then
      prefix = mod .. "::"
    end
  end
  local args = { "--exact" }
  for _, name in ipairs(scope == "File" and all or { nearest }) do
    table.insert(args, prefix .. name)
  end
  if scope ~= "Debug" then
    ctx.exact = true
    table.insert(argv, "--")
    return run(ctx, vim.list_extend(argv, args))
  end
  run(ctx, vim.list_extend(argv, { "--no-run", "--message-format=json" }), function(data)
    local binaries = {}
    for line in data:gmatch("[^\n]+") do
      local msg = vim.json.decode(line)
      if msg.reason == "compiler-artifact" and msg.profile.test and type(msg.executable) == "string" then
        table.insert(binaries, msg.executable)
      end
    end
    local function use(path)
      if path then
        debug("rust-gdb", path, args, ctx.root)
      end
    end
    if #binaries == 1 then
      use(binaries[1])
    else
      vim.ui.select(binaries, { prompt = "Test executable" }, use)
    end
  end)
end

local function ensure_saved(ctx)
  for _, info in ipairs(vim.fn.getbufinfo({ bufmodified = 1 })) do
    if vim.bo[info.bufnr].buftype == "" and info.name ~= "" and vim.fs.relpath(ctx.root, info.name) then
      error("Save " .. info.name .. " first", 0)
    end
  end
end

local function ctest(ctx, scope)
  local adapter = require("framework.ctest")
  ctx.dir, ctx.root = adapter.directory(ctx.file, ctx.root)
  ensure_saved(ctx)
  local function select_case(result)
    if result.code ~= 0 then
      error("Cannot list CTest tests: " .. result.stderr, 0)
    end
    if api.nvim_get_current_win() ~= ctx.win or api.nvim_buf_get_name(0) ~= ctx.file then
      return vim.notify("Source changed during CTest discovery. Run again.")
    end
    ensure_saved(ctx)
    adapter.select(ctx, scope, vim.json.decode(result.stdout), function(argv)
      run(ctx, argv)
    end, debug)
  end
  M.job = vim.system(
    { "ctest", "--test-dir", ctx.dir, "--show-only=json-v1" },
    { text = true, cwd = ctx.root, timeout = 60000 },
    vim.schedule_wrap(function(result)
      M.job = nil
      local ok, err = pcall(select_case, result)
      if not ok then
        vim.notify(tostring(err), vim.log.levels.WARN)
      end
    end)
  )
end

function M.start(scope)
  if M.job then
    return vim.notify("Tests already running")
  end
  project.source()
  local ft = vim.bo.filetype
  local adapter = ({ go = go, python = python, rust = rust, c = ctest, cpp = ctest })[ft]
  if not adapter then
    return vim.notify("Open a C, C++, Rust, Go or Python file first")
  end
  local markers = ({
    go = "go.mod",
    rust = "Cargo.toml",
    python = { { "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini" }, ".git" },
  })[ft]
  local ctx = {
    root = project.root(markers or "CMakeLists.txt"),
    ctest = {},
    file = api.nvim_buf_get_name(0),
    win = api.nvim_get_current_win(),
  }
  local ok, err = pcall(function()
    if adapter ~= ctest then
      ensure_saved(ctx)
    end
    adapter(ctx, scope, ctx.file)
  end)
  if not ok then
    vim.notify(tostring(err), vim.log.levels.WARN)
  end
end
return M
