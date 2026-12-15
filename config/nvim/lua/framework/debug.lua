local dap, ui = require("dap"), require("dapui")
for _, command in ipairs({ "gdb", "rust-gdb" }) do
  dap.adapters[command] =
    { type = "executable", command = command, args = { "--quiet", "--interpreter=dap" } }
end
for _, lang in ipairs({ "c", "cpp", "rust" }) do
  dap.configurations[lang] = {
    {
      name = "Debug executable",
      type = lang == "rust" and "rust-gdb" or "gdb",
      request = "launch",
      cwd = "${workspaceFolder}",
      program = function()
        return vim.fn.input("Executable: ", vim.fn.getcwd() .. "/", "file")
      end,
    },
  }
end
dap.adapters.go = {
  type = "server",
  port = "${port}",
  executable = { command = "dlv", args = { "dap", "--listen=127.0.0.1:${port}" } },
}
dap.configurations.go = {
  { name = "Current package", type = "go", request = "launch", mode = "debug", program = "${fileDirname}" },
}
dap.adapters.python =
  { type = "executable", command = vim.g.framework_debug_python, args = { "-m", "debugpy.adapter" } }
dap.configurations.python = {
  {
    name = "Debug current file",
    type = "python",
    request = "launch",
    program = "${file}",
    cwd = "${workspaceFolder}",
    console = "internalConsole",
    pythonPath = function()
      return require("framework.python")()
    end,
  },
}
ui.setup({
  icons = { expanded = "-", collapsed = "+", current_frame = ">" },
  controls = { enabled = false },
  layouts = {
    {
      position = "left",
      size = vim.g.framework_settings["neovim.debug"],
      elements = { "scopes", "watches", "stacks", "breakpoints" },
    },
    { position = "bottom", size = 8, elements = { "repl", "console" } },
  },
})
dap.listeners.after.event_initialized.framework = function()
  ui.open()
end
dap.listeners.before.event_terminated.framework = function()
  ui.close()
end
dap.listeners.before.event_exited.framework = function()
  ui.close()
end
dap.listeners.before.disconnect.framework = function()
  ui.close()
end

local function bind(key, action, desc)
  require("framework.keys")("n", key, action, { desc = "DAP: " .. desc })
end
bind("breakpoint", dap.toggle_breakpoint, "Breakpoint")
bind("condition", function()
  dap.set_breakpoint(vim.fn.input("Condition: "))
end, "Conditional breakpoint")
bind("continue", dap.continue, "Start / continue")
bind("over", dap.step_over, "Step over")
bind("into", dap.step_into, "Step into")
bind("out", dap.step_out, "Step out")
bind("pause", dap.pause, "Pause")
bind("stop", dap.terminate, "Stop")
bind("inspect", function()
  ui.eval()
end, "Inspect expression")
bind("panels", ui.toggle, "Toggle debugger panels")
