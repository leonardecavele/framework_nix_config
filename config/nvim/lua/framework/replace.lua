local M = {}
local api = vim.api
-- Bound both the rg stream and the expanded before/after lines in quickfix.
local max_bytes, max_file_bytes = 8 * 1024 * 1024, 2 * 1024 * 1024
local narrow = "Too many results. Narrow the search."

-- ripgrep supplies the byte ranges and the expanded captures, including repeated matches on one line.
local function parse(job, dir)
  if job.code == 1 then
    return {}
  end
  assert(job.code == 0, job.stderr ~= "" and job.stderr or "Search timed out")
  local matches, size = {}, 0
  for line in job.stdout:gmatch("[^\n]+") do
    local record = vim.json.decode(line)
    local data = record.data
    if record.type == "match" then
      assert(data.lines.text and data.path.text, "Cannot edit non-UTF-8 data")
      local path = vim.fs.normalize(dir .. "/" .. data.path.text, { expand_env = false })
      local old = data.lines.text:gsub("\r?\n$", "")
      for _, m in ipairs(data.submatches) do
        local new = assert(m.replacement.text, "Unsupported replacement")
        size = size + #old * 2 + #new + #path
        assert(#matches < 5000 and size <= max_bytes, narrow)
        table.insert(matches, {
          filename = path,
          lnum = data.line_number,
          col = m.start + 1,
          text = old .. "  ->  " .. old:sub(1, m.start) .. new .. old:sub(m["end"] + 1),
          user_data = { path = path, line = data.line_number, old = old, new = new, finish = m["end"] },
        })
      end
    end
  end
  return matches
end

function M.search(root, pattern, replacement, kind, directory, callback)
  assert(pattern ~= "", "Empty search")
  local dir = vim.uv.fs_realpath(vim.fs.joinpath(root, directory or "."))
  assert(
    dir and vim.fn.isdirectory(dir) == 1 and vim.fs.relpath(vim.uv.fs_realpath(root), dir),
    "Choose a directory inside the project"
  )
  local args =
    { "rg", "--no-config", "--json", "--max-filesize", tostring(max_file_bytes), "--replace=" .. replacement }
  if kind and kind ~= "" then
    vim.list_extend(args, { "--type=" .. kind })
  end
  vim.list_extend(args, { "--", pattern, "." })
  local chunks, size = {}, 0
  local process, read_error
  local function collect(err, data)
    if err then
      read_error = err
    end
    if not data or read_error or size > max_bytes then
      return
    end
    size = size + #data
    if size > max_bytes then
      return process:kill(15)
    end
    table.insert(chunks, data)
  end
  local opts = { cwd = dir, text = true, timeout = 15000, stdout = collect }
  process = vim.system(
    args,
    opts,
    vim.schedule_wrap(function(job)
      if size > max_bytes then
        return vim.notify(narrow, vim.log.levels.WARN)
      end
      if read_error or job.signal ~= 0 then
        return vim.notify(read_error or "Search interrupted. Search again.", vim.log.levels.WARN)
      end
      job.stdout = table.concat(chunks)
      local ok, matches = pcall(parse, job, dir)
      if not ok then
        return vim.notify(tostring(matches), vim.log.levels.WARN)
      end
      callback(matches)
    end)
  )
end

function M.preview(entries, first, last)
  local changes, disk = {}, {}
  for i = first, last do
    local item = entries[i]
    local data = item.user_data
    -- Quickfix follows buffer renames and adjusts line numbers after edits.
    local path = item.filename or (api.nvim_buf_is_valid(item.bufnr) and api.nvim_buf_get_name(item.bufnr))
    if path ~= data.path or item.lnum ~= data.line or vim.uv.fs_realpath(path) ~= path then
      return vim.notify("File moved or changed. Search again.", vim.log.levels.WARN)
    end
    if not disk[path] then
      local stat = vim.uv.fs_stat(path)
      if not stat or stat.type ~= "file" or stat.size > max_file_bytes or vim.fn.filereadable(path) == 0 then
        return vim.notify("File unavailable or too large. Search again.", vim.log.levels.WARN)
      end
      disk[path] = vim.fn.readfile(path)
    end
    local row = item.lnum - 1
    if disk[path][item.lnum] ~= data.old then
      return vim.notify("Stale result. Search again.", vim.log.levels.WARN)
    end
    local uri = vim.uri_from_fname(path)
    changes[uri] = changes[uri] or {}
    table.insert(changes[uri], {
      newText = data.new,
      range = {
        start = { line = row, character = item.col - 1 },
        ["end"] = { line = row, character = data.finish },
      },
    })
  end
  return require("framework.review").offer({ changes = changes }, "utf-8")
end

local latest
function M.open()
  local root = require("framework.project").root()
  local pattern = vim.fn.input("Project regex ((?i) ignores case): ")
  if pattern == "" then
    return
  end
  local replacement = vim.fn.input("Replacement ($1 for captures): ")
  local kind = vim.fn.input("rg file type (blank for all): ")
  local directory = vim.fn.input("Directory under " .. root .. ": ", ".")
  local tab = api.nvim_get_current_tabpage()
  local function show(matches)
    if latest ~= show then
      return
    end
    if api.nvim_get_current_tabpage() ~= tab or require("framework.project").root() ~= root then
      return vim.notify("Project changed. Search again.")
    end
    if #matches == 0 then
      return vim.notify("No matches")
    end
    vim.fn.setqflist(
      {},
      " ",
      { title = "Replace | r selected, R all", items = matches, context = "framework_replace" }
    )
    vim.cmd.copen()
  end
  latest = show
  local ok, err = pcall(M.search, root, pattern, replacement, kind, directory, show)
  if not ok then
    vim.notify(tostring(err), vim.log.levels.WARN)
  end
end

return M
