-- Run only against the example copies, from the project root.
local api = vim.api
local function check()
  local ft = vim.bo.filetype
  local cfg = {
    c = { "build/c-demo", "c-demo", "1 tests passed" },
    cpp = { "build/cpp-demo", "cpp-demo", "1 tests passed" },
    rust = { "target/debug/debug-demo", "src/answer.rs", "positive" },
    python = { "main.py", "test_answer.py", "1 passed" },
  }
  local program, file, expected = unpack(assert(cfg[ft]))
  local runner, root = require("framework.run"), vim.fn.getcwd()
  local config = runner.resolve({
    type = ft == "python" and "debugpy" or ft == "rust" and "rust-gdb" or "gdb",
    name = "Fixture",
    program = "${workspaceFolder}/" .. program,
    request = "launch",
  }, root, api.nvim_buf_get_name(0))
  runner.launch(config)
  assert(
    vim.wait(15000, function()
      return runner.status == "exit 0"
    end),
    runner.status
  )
  assert(
    vim.wait(3000, function()
      return table.concat(api.nvim_buf_get_lines(runner.buf, 0, -1, false)):find("42")
    end),
    "No program output"
  )
  vim.cmd.RunPanel()
  vim.cmd.RunPanel()
  assert(api.nvim_get_current_buf() == runner.buf)
  vim.cmd.RunPanel()
  if ft == "python" or ft == "rust" then
    vim.cmd.edit(file)
    assert(vim.fn.search("positive(", "w") > 0)
  end
  local tests = require("framework.tests")
  if ft == "c" or ft == "cpp" then
    -- Check the launch payload even on builders that cannot trace a process.
    local dap, launch = require("dap"), nil
    local run = dap.run
    dap.run = function(payload)
      launch = payload
    end
    vim.cmd.TestDebug()
    assert(tests.job, "CTest discovery blocked the editor")
    vim.cmd.enew()
    assert(vim.wait(40000, function()
      return not tests.job
    end))
    assert(not launch, "Started a debugger after leaving the source file")
    vim.cmd.edit(root .. "/main." .. ft)
    vim.cmd.TestDebug()
    assert(
      vim.wait(40000, function()
        return launch ~= nil
      end),
      "No CTest debug configuration"
    )
    dap.run = run
    assert(launch and launch.type == "gdb" and launch.program == root .. "/" .. program)
    assert(launch.env == nil, "GDB must inherit the environment for ordinary CTest cases")
  end
  for _, scope in ipairs({ "Nearest", "File", "Suite" }) do
    vim.cmd("Test" .. scope)
    assert(tests.job, "No test job " .. scope)
    assert(
      vim.wait(40000, function()
        return not tests.job
      end),
      "Test timeout"
    )
    local output = table.concat(api.nvim_buf_get_lines(tests.buf, 0, -1, false), "\n")
    assert(tests.code == 0, output)
    if ft == "c" or ft == "cpp" then
      assert(output:find(scope == "Suite" and "out of 2" or "out of 1", 1, true), output)
      assert(output:find(file, 1, true), output)
    else
      assert(output:find(scope == "Nearest" and "1 passed" or "2 passed", 1, true), output)
      if scope == "Nearest" then
        assert(output:find(expected, 1, true), output)
      end
    end
    vim.cmd.TestResults()
  end
  -- Check a real failure without modifying an example or relying on a project cache.
  local tmp = vim.fn.tempname()
  vim.fn.mkdir(tmp, "p")
  local path, row
  if ft == "rust" then
    vim.fn.mkdir(tmp .. "/src")
    vim.fn.writefile(
      { "[package]", 'name = "failure"', 'version = "0.1.0"', 'edition = "2024"' },
      tmp .. "/Cargo.toml"
    )
    vim.fn.writefile({ '#[path="cases.rs"]', "mod renamed;" }, tmp .. "/src/lib.rs")
    path, row = tmp .. "/src/cases.rs", 3
    vim.fn.writefile({ "#[test]", "fn intentional() {", '    panic!("expected failure");', "}" }, path)
    vim.cmd.edit(path)
    local env, notify, warning = vim.env.PATH, vim.notify
    vim.notify = function(msg)
      warning = msg
    end
    vim.env.PATH = tmp
    vim.cmd.TestSuite()
    vim.env.PATH, vim.notify = env, notify
    assert(not tests.job and warning:find("Missing test command in project environment: cargo", 1, true))
    vim.cmd.TestNearest()
    assert(tests.job and vim.wait(40000, function()
      return not tests.job
    end))
    assert(tests.code == 0 and vim.fn.getline(1):find("No Rust tests matched", 1, true))
    vim.cmd.TestResults()
  elseif ft == "python" then
    vim.fn.writefile({ "[tool.pytest.ini_options]" }, tmp .. "/pyproject.toml")
    path, row = tmp .. "/test_failure.py", 2
    vim.fn.writefile({ "def test_fixture():", "    assert False" }, path)
    vim.cmd.edit(path)
  else
    path, row = tmp .. "/CMakeLists.txt", 4
    vim.fn.writefile({
      "cmake_minimum_required(VERSION 3.16)",
      "project(failure NONE)",
      "enable_testing()",
      "add_test(NAME intentional COMMAND false)",
    }, path)
    assert(vim.system({ "cmake", "-S", tmp, "-B", tmp .. "/build" }):wait().code == 0)
    local src = tmp .. "/test." .. ft
    vim.fn.writefile({ "// fixture" }, src)
    vim.cmd.edit(src)
  end
  vim.cmd.TestSuite()
  assert(tests.job and vim.wait(30000, function()
    return not tests.job
  end) and tests.code ~= 0)
  assert(vim.b.framework_panel == "tests")
  -- A refused run in another project must not replace the source map of these results.
  vim.cmd.TestResults()
  vim.cmd.edit(root .. "/" .. (ft == "rust" and "src/main.rs" or "main." .. (ft == "python" and "py" or ft)))
  api.nvim_buf_set_lines(0, -1, -1, false, { "" })
  vim.cmd.TestSuite()
  assert(not tests.job and vim.bo.modified)
  vim.cmd.TestResults()
  vim.fn.maparg("<CR>", "n", false, true).callback()
  assert(
    api.nvim_buf_get_name(0) == path and vim.fn.line(".") == row,
    table.concat(api.nvim_buf_get_lines(tests.buf, 0, -1, false), "\n")
  )
  assert(vim.v.errmsg == "", vim.v.errmsg)
  print(ft .. ": run, output, nearest, file, suite and failed-test navigation OK")
end
local ok, failure = xpcall(check, debug.traceback)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
