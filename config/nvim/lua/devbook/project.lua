local api = vim.api
local M = {}

function M.root(markers)
  local path = api.nvim_buf_get_name(0)
  if vim.bo.buftype ~= "" or path == "" then path = vim.t.devbook_file or vim.fn.getcwd() end
  return vim.fs.root(path, markers or { { ".git", "Cargo.toml", "pyproject.toml", "CMakeLists.txt", "Makefile" } })
    or (vim.fn.isdirectory(path) == 1 and path or vim.fs.dirname(path))
end

function M.source()
  if vim.bo.buftype == "" then return end
  local last = vim.t.devbook_win
  if last and api.nvim_win_is_valid(last) and api.nvim_win_get_tabpage(last) == api.nvim_get_current_tabpage()
      and vim.bo[api.nvim_win_get_buf(last)].buftype == "" then
    return api.nvim_set_current_win(last)
  end
  for _, win in ipairs(api.nvim_tabpage_list_wins(0)) do
    if vim.bo[api.nvim_win_get_buf(win)].buftype == "" and api.nvim_win_get_config(win).relative == "" then
      api.nvim_set_current_win(win)
      return
    end
  end
  vim.cmd("botright new")
end

api.nvim_create_autocmd({ "BufEnter", "WinEnter" }, { callback = function(ev)
  if vim.bo[ev.buf].buftype == "" and api.nvim_win_get_config(0).relative == "" and ev.file ~= "" then
    vim.t.devbook_file, vim.t.devbook_win = api.nvim_buf_get_name(ev.buf), api.nvim_get_current_win()
  end
end })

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
  local dir = M.root(".git")
  if not vim.uv.fs_stat(dir .. "/.git") then return vim.notify("No Git repository", vim.log.levels.WARN) end
  M.terminal("devbook_git", { "lazygit" }, dir)
end
return M
