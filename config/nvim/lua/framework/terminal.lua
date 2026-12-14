local api, project = vim.api, require("framework.project")
local M = {}

local function refresh()
  for _, info in ipairs(vim.fn.getbufinfo({ buflisted = 1, bufloaded = 1 })) do
    if info.changed == 0 and vim.bo[info.bufnr].buftype == "" then
      vim.cmd("silent checktime " .. info.bufnr)
    end
  end
  require("gitsigns").refresh()
  if package.loaded["neo-tree.sources.manager"] then
    require("neo-tree.sources.manager").refresh("filesystem")
  end
end

-- Only publish a session after the job starts. Capture its owner: the user
-- can switch tabs or start a different session before the process exits.
function M.toggle(name, argv, cwd)
  local tab = api.nvim_get_current_tabpage()
  local sessions = vim.t[tab][name] or {}
  -- Hidden consultation panels must never reopen a writable Settings session.
  local key = name == "framework_settings" and table.concat(argv, " ") or cwd
  local buf = sessions[key]
  local vertical = name == "codex"
  if buf and api.nvim_buf_is_valid(buf) and vim.bo[buf].buftype == "terminal" then
    local win = vim.fn.bufwinid(buf)
    if vertical then
      vim.notify("Codex already running in this project. Finish it before starting a new request.")
    end
    if win > 0 then
      if vertical then
        api.nvim_set_current_win(win)
        vim.cmd.startinsert()
      else
        api.nvim_win_hide(win)
        if name == "framework_git" then
          refresh()
        end
      end
      return
    end
    vim.cmd((vertical and "botright vertical sbuffer " or "botright sbuffer ") .. buf)
  else
    vim.cmd(vertical and "botright vnew" or "botright new")
    buf = api.nvim_get_current_buf()
    vim.b[buf].framework_panel = name
    vim.bo[buf].bufhidden = "hide"
    local ok, job = pcall(vim.fn.jobstart, argv, {
      term = true,
      cwd = cwd,
      on_exit = vim.schedule_wrap(function(_, code)
        if api.nvim_tabpage_is_valid(tab) then
          local current = vim.t[tab][name] or {}
          if current[key] == buf then
            current[key] = nil
            vim.t[tab][name] = current
          end
        end
        if api.nvim_buf_is_valid(buf) and vim.bo[buf].buftype == "terminal" then
          if code == 0 then
            api.nvim_buf_delete(buf, {})
          else
            vim.notify(argv[1] .. " exited with status " .. code, vim.log.levels.WARN)
          end
        end
        if name == "framework_git" then
          refresh()
        end
      end),
    })
    if not ok or not job or job <= 0 then
      if not vim.bo[buf].modified then
        api.nvim_buf_delete(buf, {})
      end
      return vim.notify("Cannot start " .. argv[1] .. " in " .. cwd, vim.log.levels.WARN)
    end
    sessions[key] = buf
    vim.t[tab][name] = sessions
  end
  if name == "framework_settings" then
    api.nvim_win_set_height(0, math.floor(vim.o.lines * 0.85))
  elseif not vertical then
    api.nvim_win_set_height(
      0,
      name == "framework_git" and math.floor(vim.o.lines * vim.g.framework_settings["neovim.gitHeight"] / 100)
        or vim.g.framework_settings["neovim.terminal"]
    )
  end
  vim.cmd.startinsert()
end

function M.git()
  local dir = project.git_root()
  if not dir then
    return vim.notify("No Git repository", vim.log.levels.WARN)
  end
  M.toggle("framework_git", { "lazygit" }, dir)
end
return M
