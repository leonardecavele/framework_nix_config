-- Codex reads saved files itself. No buffer text in argv, shell, or a temporary file.
local function launch(task, args)
  local file = vim.api.nvim_buf_get_name(0)
  local cwd = vim.fs.root(0, ".git")
    or vim.fs.root(0, { "Cargo.toml", "pyproject.toml", "CMakeLists.txt", "Makefile" })
    or (file ~= "" and vim.fs.dirname(file) or vim.fn.getcwd())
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
    argv[#argv + 1] = ("%s in file %s%s. Do not edit files. Show proposed changes as a diff."):format(
      task or "Review the selected code",
      vim.json.encode(path),
      range
    )
  end
  vim.cmd("botright vnew")
  local buf = vim.api.nvim_get_current_buf()
  vim.b[buf].devbook_panel = "codex"
  vim.fn.jobstart(argv, {
    term = true,
    cwd = cwd,
    on_exit = function(_, code)
      if code == 0 then
        vim.schedule(function()
          if vim.api.nvim_buf_is_valid(buf) and vim.bo[buf].buftype == "terminal" then
            vim.api.nvim_buf_delete(buf, {})
          end
        end)
      end
    end,
  })
  vim.cmd.startinsert()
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
command("CodexFix", "f", "Codex suggest corrections", "Suggest corrections")
command("CodexDoc", "d", "Codex suggest docstrings", "Propose docstrings or documentation comments")
command("CodexReview", "r", "Codex review code", "Review correctness, risks and missing tests")
