-- CTest identifies executables, not source-level test macros. Resolve the owning
-- CMake target with compile_commands.json and ask when it has multiple cases.
local M = {}

function M.directory(file, root)
  local build = vim.env.CMAKE_BUILD_DIR or "build"
  if vim.startswith(build, "/") then
    return build, root
  end
  -- Subprojects can contain a CMakeLists.txt but share their parent's build.
  for dir in vim.fs.parents(file) do
    local path = dir .. "/" .. build
    if vim.fn.filereadable(path .. "/CTestTestfile.cmake") == 1 then
      return path, dir
    end
    if vim.uv.fs_stat(dir .. "/.git") then
      break
    end
  end
  error("Configure CMake with CTest and build the tests first")
end

function M.select(ctx, scope, manifest, run, debug)
  local dir, file, targets = ctx.dir, ctx.file, {}
  local argv = { "ctest", "--test-dir", dir }
  local db = dir .. "/compile_commands.json"
  if scope ~= "Suite" and vim.fn.filereadable(db) == 1 then
    for _, entry in ipairs(vim.json.decode(table.concat(vim.fn.readfile(db), "\n"))) do
      if entry.file == file then
        local target = (entry.output or entry.command or ""):match("CMakeFiles/([^/]+)%.dir/")
        if target then
          targets[target] = true
        end
      end
    end
  end
  local matching, all = {}, {}
  for _, test in ipairs(manifest.tests) do
    local bt = manifest.backtraceGraph
    local node = test.backtrace and bt.nodes[test.backtrace + 1]
    if node then
      ctx.ctest[test.name] = { file = bt.files[node.file + 1], line = node.line or 1 }
    end
    table.insert(all, test)
    if test.command and targets[vim.fs.basename(test.command[1])] then
      table.insert(matching, test)
    end
  end
  assert(#all > 0, "No CTest cases registered")
  vim.list_extend(argv, { "--output-on-failure", "--no-tests=error" })
  if scope == "Suite" then
    return run(argv)
  end
  local function execute(cases)
    if scope == "Debug" then
      local test, cwd, env = cases[1], dir, nil
      if not test.command then
        return vim.notify("Build the test executable first")
      end
      for _, prop in ipairs(test.properties) do
        if prop.name == "WORKING_DIRECTORY" then
          cwd = prop.value
        end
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
    local patterns = vim.tbl_map(function(t)
      return (t.name:gsub("([%.%+%*%?%^%$%(%)%[%]%|\\])", "\\%1"))
    end, cases)
    run(vim.list_extend(argv, { "-R", "^(" .. table.concat(patterns, "|") .. ")$" }))
  end
  if #matching == 1 or (#matching > 0 and scope == "File") then
    return execute(matching)
  end
  vim.ui.select(#matching > 0 and matching or all, {
    prompt = "Choose CTest case",
    format_item = function(test)
      return test.name
    end,
  }, function(t)
    if t then
      execute({ t })
    end
  end)
end

return M
