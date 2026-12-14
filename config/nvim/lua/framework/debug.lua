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
    { position = "left", size = 38, elements = { "scopes", "watches", "stacks", "breakpoints" } },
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
  vim.keymap.set("n", key, action, { desc = "DAP: " .. desc })
end
bind("<leader>db", dap.toggle_breakpoint, "Breakpoint")
bind("<leader>dB", function()
  dap.set_breakpoint(vim.fn.input("Condition: "))
end, "Conditional breakpoint")
bind("<F5>", dap.continue, "Start / continue")
bind("<F10>", dap.step_over, "Step over")
bind("<F11>", dap.step_into, "Step into")
bind("<F12>", dap.step_out, "Step out")
bind("<leader>dp", dap.pause, "Pause")
bind("<leader>dq", dap.terminate, "Stop")
bind("<leader>de", function()
  ui.eval()
end, "Inspect expression")
bind("<leader>du", ui.toggle, "Toggle debugger panels")
