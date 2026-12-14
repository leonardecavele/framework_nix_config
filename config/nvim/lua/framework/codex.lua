-- Codex reads saved files itself. No buffer text in argv, shell, or a temporary file.
local function launch(task, args)
  local file = vim.api.nvim_buf_get_name(0)
  local project = require("framework.project")
  local cwd = project.git_root() or project.root()
  local argv = { "codex", "--sandbox", "read-only" }
  if task or args.range > 0 then
    if vim.bo.buftype ~= "" or vim.bo.modified or vim.fn.filereadable(file) == 0 then
      vim.notify("Save a file before asking Codex about it", vim.log.levels.WARN)
      return
    end
    if not vim.deep_equal(vim.fn.readfile(file), vim.api.nvim_buf_get_lines(0, 0, -1, false)) then
      vim.notify("File changed on disk. Review with :checktime first", vim.log.levels.WARN)
      return
    end
    local path = vim.fs.relpath(cwd, file) or file
    local range = args.range > 0 and (" lines %d-%d"):format(args.line1, args.line2) or ""
    argv[#argv + 1] = ("%s in file %s%s. Do not edit files."):format(
      task or "Review the selected code",
      vim.json.encode(path),
      range
    )
  end
  require("framework.terminal").toggle("codex", argv, cwd)
end

local function command(name, key, description, task)
  vim.api.nvim_create_user_command(name, function(args)
    launch(task, args)
  end, {
    range = true,
    desc = description,
  })
  vim.keymap.set(
    { "n", "x" },
    "<leader>a" .. key,
    ":" .. name .. "<CR>",
    { desc = "Codex: " .. description, silent = true }
  )
end
command("Codex", "c", "Open Codex")
command("CodexExplain", "e", "Codex explain code", "Explain the code")
command(
  "CodexFix",
  "f",
  "Codex suggest corrections",
  "Suggest corrections and include the exact replacement in a code block for the requested lines"
)
command("CodexDoc", "d", "Codex suggest docstrings", "Propose docstrings or documentation comments")
command("CodexReview", "r", "Codex review code", "Review correctness, risks and missing tests")

-- A deliberately narrow handoff from the terminal. The user chooses both
-- endpoints and the register. A proposal is never interpreted as a command.
vim.api.nvim_create_user_command("CodexPreview", function(args)
  if args.range == 0 or not args.args:match("^[a-z0+]$") or vim.bo.buftype ~= "" then
    return vim.notify("Select lines and use :'<,'>CodexPreview a (register a-z, 0 or +)", vim.log.levels.WARN)
  end
  local lines = vim.fn.getreg(args.args, 1, true)
  if #lines == 0 then
    return vim.notify("Empty register", vim.log.levels.WARN)
  end
  local change = {
    range = {
      start = { line = args.line1 - 1, character = 0 },
      ["end"] = { line = args.line2 - 1, character = #vim.fn.getline(args.line2) },
    },
    newText = table.concat(lines, "\n"),
  }
  require("framework.review").offer({ changes = { [vim.uri_from_bufnr(0)] = { change } } }, "utf-8")
end, { range = true, nargs = 1, desc = "Preview a literal replacement from a register" })
