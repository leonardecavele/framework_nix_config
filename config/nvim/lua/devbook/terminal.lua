local api, project = vim.api, require("devbook.project")
local M = {}

local function refresh()
  for _, info in ipairs(vim.fn.getbufinfo({ buflisted = 1, bufloaded = 1 })) do
    if info.changed == 0 and vim.bo[info.bufnr].buftype == "" then
      vim.cmd("silent checktime " .. info.bufnr)
    end
  end
  require("gitsigns").refresh()
  if package.loaded["neo-tree.sources.manager"] then require("neo-tree.sources.manager").refresh("filesystem") end
end

function M.terminal(name, argv, cwd)
  local sessions = vim.t[name] or {}
  local buf = sessions[cwd]
  if buf and api.nvim_buf_is_valid(buf) then
    local win = vim.fn.bufwinid(buf)
    if win > 0 then
      api.nvim_win_hide(win)
      if name == "devbook_git" then refresh() end
      return
    end
    vim.cmd("botright sbuffer " .. buf)
  else
    vim.cmd("botright new")
    buf = api.nvim_get_current_buf()
    sessions[cwd] = buf
    vim.t[name] = sessions
    vim.b[buf].devbook_panel = name
    vim.bo[buf].bufhidden = "hide"
    vim.fn.jobstart(argv, {
      term = true, cwd = cwd,
      on_exit = vim.schedule_wrap(function()
        if api.nvim_buf_is_valid(buf) then api.nvim_buf_delete(buf, { force = true }) end
        if name == "devbook_git" then refresh() end
      end),
    })
  end
  api.nvim_win_set_height(0, name == "devbook_git" and math.floor(vim.o.lines * 0.82) or 13)
  vim.cmd.startinsert()
end

function M.git()
  local dir = project.git_root()
  if not dir then return vim.notify("No Git repository", vim.log.levels.WARN) end
  M.terminal("devbook_git", { "lazygit" }, dir)
end
return M
