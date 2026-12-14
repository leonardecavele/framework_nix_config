-- Run the project's own test commands. Keep stdout, stderr and locations together.
local api, project = vim.api, require("devbook.project")
local M = {}

local function jump(next_error)
  local lines = api.nvim_buf_get_lines(M.buf, 0, -1, false)
  local i = vim.fn.line(".")
  for offset = next_error and 1 or 0, #lines do
    local n = (i + offset - 1) % #lines + 1
    local line = lines[n]
    local path, row = line:match("([%w_./+-]+%.%w+):(%d+)")
    if path and not vim.startswith(path, "/") then path = M.root .. "/" .. path end
    if not path or vim.fn.filereadable(path) == 0 then
      local name = line:match("Test%s+#%d+:%s+(.-)%.%.+%*%*%*")
      local test = name and M.ctest[vim.trim(name)]
      if test then path, row = test.file, test.line end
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
  if not M.buf or not api.nvim_buf_is_valid(M.buf) then return vim.notify("No test results yet") end
  local win = vim.fn.bufwinid(M.buf)
  if win > 0 then return api.nvim_win_hide(win) end
  vim.cmd("botright sbuffer " .. M.buf)
  api.nvim_win_set_height(0, 12)
  vim.wo.winbar = "Tests | Enter jump | ]e next location | q hide"
end

local function output(lines)
  if not api.nvim_buf_is_valid(M.buf) then return end
  vim.bo[M.buf].modifiable = true
  api.nvim_buf_set_lines(M.buf, 0, -1, false, lines)
  vim.bo[M.buf].modifiable = false
end

local function run(ctx, argv, on_success)
  if not M.buf or not api.nvim_buf_is_valid(M.buf) then
    M.buf = api.nvim_create_buf(false, true)
    vim.b[M.buf].devbook_panel = "tests"
    vim.bo[M.buf].bufhidden = "hide"
    vim.keymap.set("n", "<CR>", function() jump(false) end, { buffer = M.buf, desc = "Tests: Jump to source" })
    vim.keymap.set("n", "]e", function() jump(true) end, { buffer = M.buf, desc = "Tests: Next location" })
    vim.keymap.set("n", "q", M.toggle, { buffer = M.buf, desc = "Tests: Hide results" })
  end
  if vim.fn.bufwinid(M.buf) < 0 then M.toggle() end
  local heading = table.concat(argv, " ")
  output({ "Running | " .. heading })
  M.root, M.ctest, M.code = ctx.root, ctx.ctest, nil
  M.job = vim.system(argv, { cwd = M.root, text = true }, vim.schedule_wrap(function(res)
    M.code, M.job = res.code, nil
    local lines = { "Exit " .. res.code .. " | " .. heading }
    vim.list_extend(lines, vim.split(res.stdout .. "\n" .. res.stderr, "\n", { plain = true }))
    output(lines)
    if res.code == 0 and on_success then on_success(res.stdout) end
  end))
end

local function debug(kind, program, args, cwd, extra)
  project.source()
  require("dap").run(vim.tbl_extend("force", {
    name = "Debug test", type = kind, request = "launch", program = program, args = args, cwd = cwd,
  }, extra or {}))
end

local function names(lang)
  local pattern = lang == "rust" and "(function_item) @fn" or "(function_definition) @fn"
  local query = vim.treesitter.query.parse(lang, pattern)
  local tree = vim.treesitter.get_parser(0, lang):parse()[1]
  local found, nearest = {}, nil
  for _, node in query:iter_captures(tree:root(), 0) do
    local name = vim.treesitter.get_node_text(node:field("name")[1], 0)
    local test = lang == "python" and vim.startswith(name, "test")
    if lang == "rust" then
      local attr = node:prev_named_sibling()
      while attr and attr:type() == "attribute_item" do
        if vim.treesitter.get_node_text(attr, 0):match("test%s*[%](]") then test = true end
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
      if node:start() < vim.fn.line(".") then nearest = name end
    end
  end
  assert(found[1], "No test function found in this file")
  return found, nearest or found[1]
end

local function python(ctx, scope, file)
  local interpreter = require("devbook.python")(ctx.root)
  local args = { "--tb=short", "--color=no" }
  if scope ~= "Suite" then
    if scope ~= "File" then file = file .. "::" .. select(2, names("python")) end
    table.insert(args, file)
  end
  if scope == "Debug" then
    debug("python", nil, args, ctx.root, { module = "pytest", pythonPath = interpreter, console = "internalConsole" })
  else
    run(ctx, vim.list_extend({ interpreter, "-m", "pytest" }, args))
  end
end

local function rust(ctx, scope, file)
  local argv = { "cargo", "test" }
  if scope == "Suite" then return run(ctx, argv) end
  local all, nearest = names("rust")
  local relative = vim.fs.relpath(ctx.root, file)
  local integration = relative:match("^tests/([^/]+)%.rs$")
  local prefix = ""
  if integration then
    vim.list_extend(argv, { "--test", integration })
  else
    assert(relative:match("^src/"), "Use :TestSuite for a custom Cargo target")
    local mod = relative:sub(5, -4):gsub("/mod$", ""):gsub("/", "::")
    if mod ~= "lib" and mod ~= "main" then prefix = mod .. "::" end
  end
  local args = { "--exact" }
  for _, name in ipairs(scope == "File" and all or { nearest }) do table.insert(args, prefix .. name) end
  if scope ~= "Debug" then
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
    local function use(path) if path then debug("rust-gdb", path, args, ctx.root) end end
    if #binaries == 1 then use(binaries[1]) else vim.ui.select(binaries, { prompt = "Test executable" }, use) end
  end)
end

-- CTest identifies executables, not source-level test macros. Resolve the owning
-- CMake target with compile_commands.json and ask when it has multiple cases.
local function ctest(ctx, scope, file)
  local dir = vim.env.CMAKE_BUILD_DIR or "build"
  if not vim.startswith(dir, "/") then dir = ctx.root .. "/" .. dir end
  assert(vim.fn.filereadable(dir .. "/CTestTestfile.cmake") == 1,
    "Configure CMake with CTest and build the tests first")
  local argv = { "ctest", "--test-dir", dir }
  local list = vim.system(vim.list_extend(vim.list_slice(argv), { "--show-only=json-v1" }), { text = true }):wait(10000)
  assert(list.code == 0, "Cannot list CTest tests")
  local manifest, targets = vim.json.decode(list.stdout), {}
  local db = dir .. "/compile_commands.json"
  if vim.fn.filereadable(db) == 1 then
    for _, entry in ipairs(vim.json.decode(table.concat(vim.fn.readfile(db), "\n"))) do
      if entry.file == file then
        local target = (entry.output or entry.command or ""):match("CMakeFiles/([^/]+)%.dir/")
        if target then targets[target] = true end
      end
    end
  end
  local matching, all = {}, {}
  for _, test in ipairs(manifest.tests) do
    local bt = manifest.backtraceGraph
    local node = test.backtrace and bt.nodes[test.backtrace + 1]
    if node then ctx.ctest[test.name] = { file = bt.files[node.file + 1], line = node.line or 1 } end
    table.insert(all, test)
    if test.command and targets[vim.fs.basename(test.command[1])] then table.insert(matching, test) end
  end
  assert(#all > 0, "No CTest cases registered")
  vim.list_extend(argv, { "--output-on-failure", "--no-tests=error" })
  if scope == "Suite" then return run(ctx, argv) end
  local function execute(cases)
    if scope == "Debug" then
      local test, cwd, env = cases[1], dir, nil
      if not test.command then return vim.notify("Build the test executable first") end
      for _, prop in ipairs(test.properties) do
        if prop.name == "WORKING_DIRECTORY" then cwd = prop.value end
        if prop.name == "ENVIRONMENT" then
          for _, setting in ipairs(prop.value) do
            local key, value = setting:match("^([^=]+)=(.*)$")
            env = env or {}
            env[key] = value
          end
        end
      end
      -- Omit env unless CTest sets it. An empty Lua table encodes as [] and GDB rejects it.
      return debug("gdb", test.command[1], vim.list_slice(test.command, 2), cwd, { env = env })
    end
    local patterns = vim.tbl_map(function(t) return (t.name:gsub("([%.%+%*%?%^%$%(%)%[%]%|\\])", "\\%1")) end, cases)
    run(ctx, vim.list_extend(argv, { "-R", "^(" .. table.concat(patterns, "|") .. ")$" }))
  end
  if #matching == 1 or (#matching > 0 and scope == "File") then return execute(matching) end
  vim.ui.select(#matching > 0 and matching or all, {
    prompt = "Choose CTest case", format_item = function(test) return test.name end,
  }, function(t) if t then execute({ t }) end end)
end

function M.start(scope)
  if M.job then return vim.notify("Tests already running") end
  project.source()
  local ft = vim.bo.filetype
  local adapter = ({ python = python, rust = rust, c = ctest, cpp = ctest })[ft]
  if not adapter then return vim.notify("Open a C, C++, Rust or Python file first") end
  local markers = ({
    rust = "Cargo.toml",
    python = { { "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini" }, ".git" },
  })[ft]
  local ctx = { root = project.root(markers or "CMakeLists.txt"), ctest = {} }
  if ft == "c" or ft == "cpp" then
    local build = vim.env.CMAKE_BUILD_DIR or "build"
    if not vim.startswith(build, "/") then
      for dir in vim.fs.parents(api.nvim_buf_get_name(0)) do
        if vim.fn.filereadable(dir .. "/" .. build .. "/CTestTestfile.cmake") == 1 then
          ctx.root = dir
          break
        end
        if vim.uv.fs_stat(dir .. "/.git") then break end
      end
    end
  end
  for _, info in ipairs(vim.fn.getbufinfo({ bufmodified = 1 })) do
    if vim.bo[info.bufnr].buftype == "" and info.name ~= "" and vim.fs.relpath(ctx.root, info.name) then
      return vim.notify("Save " .. info.name .. " first")
    end
  end
  local ok, err = pcall(adapter, ctx, scope, api.nvim_buf_get_name(0))
  if not ok then vim.notify(tostring(err), vim.log.levels.WARN) end
end
return M
