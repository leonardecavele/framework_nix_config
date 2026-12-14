local api = vim.api
local M = {}

local function files()
  return vim.tbl_filter(function(b)
    return b.name ~= "" and vim.bo[b.bufnr].buftype == "" and vim.fn.isdirectory(b.name) == 0
  end, vim.fn.getbufinfo({ buflisted = 1 }))
end

function M.close(buf)
  if vim.bo[buf].modified then
    return vim.notify("Save or discard this buffer explicitly first", vim.log.levels.WARN)
  end
  if vim.bo[buf].buftype ~= "" then
    return
  end
  local nextbuf
  for _, b in ipairs(files()) do
    if b.bufnr ~= buf then
      nextbuf = b.bufnr
    end
  end
  for _, win in ipairs(vim.fn.win_findbuf(buf)) do
    nextbuf = nextbuf or api.nvim_create_buf(true, false)
    api.nvim_win_set_buf(win, nextbuf)
  end
  if api.nvim_buf_is_valid(buf) then
    api.nvim_buf_delete(buf, {})
  end
end

function M.click(buf, _, button)
  if button == "m" then
    return M.close(buf)
  end
  if button == "l" then
    require("framework.project").source()
    api.nvim_set_current_buf(buf)
  end
end

function M.line()
  local parts, names, list = {}, {}, files()
  if #api.nvim_list_tabpages() > 1 then
    for i, tab in ipairs(api.nvim_list_tabpages()) do
      parts[#parts + 1] = (tab == api.nvim_get_current_tabpage() and "%#TabLineSel#" or "%#TabLine#")
        .. "%"
        .. i
        .. "T "
        .. i
        .. " %T"
    end
  end
  for _, b in ipairs(list) do
    local name = vim.fs.basename(b.name)
    names[name] = (names[name] or 0) + 1
  end
  for _, b in ipairs(list) do
    local name = vim.fs.basename(b.name)
    if names[name] > 1 then
      name = vim.fn.fnamemodify(b.name, ":~:.")
    end
    local hl = b.bufnr == api.nvim_get_current_buf() and "%#TabLineSel#" or "%#TabLine#"
    parts[#parts + 1] = hl
      .. "%"
      .. b.bufnr
      .. "@v:lua.FrameworkTabs.click@ "
      .. vim.fn.strtrans(name):gsub("%%", "%%%%")
      .. (b.changed == 1 and " +" or "")
      .. " %T"
  end
  return table.concat(parts) .. "%#TabLineFill#%="
end

_G.FrameworkTabs = M
vim.o.tabline = "%!v:lua.FrameworkTabs.line()"
vim.o.showtabline = 2
api.nvim_create_autocmd({ "BufModifiedSet", "BufFilePost" }, {
  callback = function()
    vim.cmd.redrawtabline()
  end,
})
require("framework.keys")("n", "close", function()
  M.close(api.nvim_get_current_buf())
end, { desc = "Buffers: Close file without closing splits" })
for key, step in pairs({ prev = -1, next = 1 }) do
  require("framework.keys")("n", key, function()
    local list = files()
    if #list == 0 then
      return
    end
    local i = 0
    for j, b in ipairs(list) do
      if b.bufnr == api.nvim_get_current_buf() then
        i = j
      end
    end
    M.click(list[(i - 1 + step) % #list + 1].bufnr, 1, "l")
  end, { desc = step > 0 and "Buffers: Next file" or "Buffers: Previous file" })
end
return M
