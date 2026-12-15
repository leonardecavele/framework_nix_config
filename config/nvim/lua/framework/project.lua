local api = vim.api
local M = {}

local function context()
  local path = api.nvim_buf_get_name(0)
  if vim.bo.buftype ~= "" or path == "" then
    path = vim.t.framework_file or vim.fn.getcwd()
  end
  return path
end

function M.git_root()
  return vim.fs.root(context(), ".git")
end

function M.root(markers)
  local path = context()
  return vim.fs.root(path, markers or {
    {
      ".git",
      "go.mod",
      "go.work",
      "package.json",
      "Cargo.toml",
      "pyproject.toml",
      "CMakeLists.txt",
      "Makefile",
    },
  }) or (vim.fn.isdirectory(path) == 1 and path or vim.fs.dirname(path))
end

function M.source()
  if vim.bo.buftype == "" then
    return
  end
  local last = vim.t.framework_win
  if
    last
    and api.nvim_win_is_valid(last)
    and api.nvim_win_get_tabpage(last) == api.nvim_get_current_tabpage()
    and vim.bo[api.nvim_win_get_buf(last)].buftype == ""
  then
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

api.nvim_create_autocmd({ "BufEnter", "WinEnter" }, {
  callback = function(ev)
    if vim.bo[ev.buf].buftype == "" and api.nvim_win_get_config(0).relative == "" and ev.file ~= "" then
      vim.t.framework_file, vim.t.framework_win = api.nvim_buf_get_name(ev.buf), api.nvim_get_current_win()
    end
  end,
})

return M
