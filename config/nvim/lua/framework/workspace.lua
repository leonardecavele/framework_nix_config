local map = require("framework.keys")
local api, project = vim.api, require("framework.project")
local function action(name, fn, desc)
  api.nvim_create_user_command(name, fn, { desc = desc, bar = true })
  map("n", name, "<cmd>" .. name .. "<CR>", { desc = desc })
end

local directory = vim.fn.argc() == 1 and vim.fn.isdirectory(vim.fn.argv(0)) == 1
if directory and vim.g.framework_settings["neovim.explorer"] then
  local dir = vim.fn.fnamemodify(vim.fn.argv(0), ":p")
  vim.g.loaded_netrwPlugin = 1
  api.nvim_create_autocmd("VimEnter", {
    once = true,
    callback = function()
      vim.cmd.tcd(dir)
      vim.cmd.enew()
      vim.t.framework_file = dir
      require("framework.tree").toggle(dir)
    end,
  })
end
action("Project", function()
  require("framework.tree").toggle()
end, "Project: Toggle file tree")
action("GitPanel", require("framework.terminal").git, "Git: Lazygit, stage and commit")
action("Terminal", function()
  require("framework.terminal").toggle("framework_shell", { vim.o.shell }, project.root())
end, "Terminal: Toggle project shell")
for _, name in ipairs({ "Terminal", "GitPanel", "RunPanel" }) do
  map("t", name, "<C-\\><C-n><cmd>" .. name .. "<CR>", { desc = "Panel: Toggle " .. name })
end

local problems_ready, structure_ready
local function problems(current)
  if not problems_ready then
    require("trouble").setup({
      auto_preview = false,
      indent_guides = false,
      focus = true,
      icons = { indent = { fold_open = "- ", fold_closed = "+ " } },
      modes = {
        diagnostics = {
          groups = {
            { "filename", format = "{filename} {count}" },
            { "severity", format = "{severity} {count}" },
          },
          sort = { "filename", "severity", "pos" },
          format = "{message} {code} {pos}",
        },
      },
    })
    problems_ready = true
  end
  require("trouble").toggle({ mode = "diagnostics", filter = current and { buf = 0 } or nil })
end
action("Problems", function()
  problems(false)
end, "Diagnostic: Workspace problems")
action("BufferProblems", function()
  problems(true)
end, "Diagnostic: Buffer problems")
action("FindResults", function()
  if vim.fn.getqflist({ winid = 0 }).winid > 0 then
    vim.cmd.cclose()
  else
    vim.cmd.copen()
  end
end, "Search: Toggle quickfix and usage results")
action("Structure", function()
  if not structure_ready then
    require("aerial").setup({
      backends = { "lsp", "treesitter" },
      nerd_font = false,
      filter_kind = false,
      layout = { default_direction = "right", placement = "edge", width = 30 },
      keymaps = { ["<C-j>"] = false, ["<C-k>"] = false },
    })
    structure_ready = true
  end
  require("aerial").toggle()
end, "Project: Toggle structure")
action("FocusCode", function()
  project.source()
  if package.loaded["dapui"] then
    require("dapui").close()
  end
  if package.loaded["trouble"] then
    require("trouble").close()
  end
  if package.loaded["aerial"] then
    require("aerial").close()
  end
  if package.loaded["framework.tree"] then
    require("neo-tree.command").execute({ action = "close" })
  end
  vim.cmd.cclose()
  for _, win in ipairs(api.nvim_tabpage_list_wins(0)) do
    if vim.b[api.nvim_win_get_buf(win)].framework_panel then
      api.nvim_win_hide(win)
    end
  end
end, "Windows: Hide tools and preserve source splits")
action("ProjectReplace", function()
  require("framework.replace").open()
end, "Search: Replace in project with preview")
api.nvim_create_autocmd("FileType", {
  pattern = "qf",
  callback = function(ev)
    local function replace(all, visual)
      local list = vim.fn.getqflist({ context = 1, items = 1 })
      if
        list.context ~= "framework_replace" or vim.fn.getwininfo(api.nvim_get_current_win())[1].loclist == 1
      then
        return vim.notify("Open :ProjectReplace first")
      end
      local a, b = vim.fn.line("."), visual and vim.fn.line("v") or vim.fn.line(".")
      if visual then
        vim.cmd.normal({ args = { vim.keycode("<Esc>") }, bang = true })
      end
      require("framework.replace").preview(
        list.items,
        all and 1 or math.min(a, b),
        all and #list.items or math.max(a, b)
      )
    end
    vim.keymap.set("n", "r", function()
      replace(false, false)
    end, { buffer = ev.buf, desc = "Replace: Review match" })
    vim.keymap.set("x", "r", function()
      replace(false, true)
    end, { buffer = ev.buf, desc = "Replace: Review selected matches" })
    vim.keymap.set("n", "R", function()
      replace(true, false)
    end, { buffer = ev.buf, desc = "Replace: Review all matches" })
  end,
})

action("RunProject", function()
  require("framework.run").choose(false)
end, "Run: Select configuration")
action("DebugProject", function()
  require("framework.run").choose(true)
end, "DAP: Select configuration")
action("RunPanel", function()
  require("framework.run").panel()
end, "Run: Toggle output")
action("RunStop", function()
  require("framework.run").stop(false)
end, "Run: Stop program or build")
action("RunRestart", function()
  require("framework.run").stop(true)
end, "Run: Restart program")
action("DebugRestart", function()
  require("dap").restart()
end, "DAP: Restart debug session")
for _, scope in ipairs({ "Nearest", "File", "Suite", "Debug" }) do
  action("Test" .. scope, function()
    require("framework.tests").start(scope)
  end, "Tests: " .. scope)
end
action("TestResults", function()
  require("framework.tests").toggle()
end, "Tests: Toggle results")
