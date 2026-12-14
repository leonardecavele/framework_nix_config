-- Stage text changes in scratch buffers. Approval edits the real buffers, never the files.
local api, util = vim.api, vim.lsp.util
local M = {}

local function snapshot(buf)
  local file = api.nvim_buf_get_name(buf)
  local opts = vim.bo[buf]
  assert(
    opts.buftype == "" and opts.modifiable and not opts.readonly and not opts.modified,
    "Save or review " .. file .. " before refactoring"
  )
  local stat = vim.uv.fs_stat(file)
  assert(
    stat and stat.type == "file" and vim.fn.filewritable(file) == 1,
    "Missing or read-only file: " .. file
  )
  local lines = api.nvim_buf_get_lines(buf, 0, -1, false)
  local disk = vim.fn.readfile(file)
  if #disk == 0 then
    disk = { "" }
  end
  assert(vim.deep_equal(disk, lines), "File changed on disk: " .. file)
  return {
    lines = lines,
    tick = api.nvim_buf_get_changedtick(buf),
    device = stat.dev,
    inode = stat.ino,
    size = stat.size,
    modified = stat.mtime,
  }
end

function M.prepare(edit, encoding, moved)
  local files, seen, diff = {}, {}, {}
  local function add(uri, changes, version)
    assert(vim.startswith(uri, "file:"), "Only local file edits can be reviewed")
    if moved then
      -- Match Neovim's spelling of percent escapes in the source and destination.
      uri = vim.uri_from_fname(vim.uri_to_fname(uri))
      if uri == moved.old or vim.startswith(uri, moved.old .. "/") then
        uri = moved.new .. uri:sub(#moved.old + 1)
      end
    end
    local buf = vim.uri_to_bufnr(uri)
    assert(not seen[buf], "Sequential edits to one file require separate reviews")
    seen[buf] = true
    local path = vim.uri_to_fname(uri)
    assert(vim.fn.filereadable(path) == 1, "Missing file: " .. path)
    vim.fn.bufload(buf)
    if type(version) == "number" and version > 0 then
      assert(vim.lsp.util.buf_versions[buf] == version, "Stale edit: " .. path)
    end
    local before = snapshot(buf)
    -- Neovim sorts and normalizes edits in place. Keep the reviewed copy private.
    local edits = vim.deepcopy(changes)
    local tmp = api.nvim_create_buf(false, true)
    api.nvim_buf_set_lines(tmp, 0, -1, false, before.lines)
    vim.bo[tmp].endofline = vim.bo[buf].endofline
    local ok, err = pcall(util.apply_text_edits, edits, tmp, encoding)
    local after = api.nvim_buf_get_lines(tmp, 0, -1, false)
    api.nvim_buf_delete(tmp, { force = true })
    assert(ok, err)
    if vim.deep_equal(before.lines, after) then
      return
    end
    local name = vim.fn.fnamemodify(path, ":~:.")
    table.insert(files, { buf = buf, before = before, edits = edits, path = path })
    table.insert(diff, "--- " .. name)
    table.insert(diff, "+++ " .. name)
    local delta = vim.text.diff(
      table.concat(before.lines, "\n") .. "\n",
      table.concat(after, "\n") .. "\n",
      { result_type = "unified", ctxlen = 3 }
    )
    vim.list_extend(diff, vim.split(delta, "\n", { plain = true }))
  end
  for _, op in ipairs(edit.documentChanges or {}) do
    assert(op.textDocument, "File creation, deletion and renames are excluded from text previews")
    add(op.textDocument.uri, op.edits, op.textDocument.version)
  end
  for _, uri in ipairs(vim.fn.sort(vim.tbl_keys(edit.changes or {}))) do
    add(uri, edit.changes[uri])
  end
  assert(#files > 0, "No changes")
  local function apply()
    -- Check the entire set before changing even one buffer.
    for _, file in ipairs(files) do
      assert(
        api.nvim_buf_is_loaded(file.buf)
          and api.nvim_buf_get_name(file.buf) == file.path
          and vim.deep_equal(snapshot(file.buf), file.before),
        "Preview expired: " .. file.path
      )
    end
    for _, file in ipairs(files) do
      vim.bo[file.buf].buflisted = true
      util.apply_text_edits(file.edits, file.buf, encoding)
    end
  end
  return { diff = diff, apply = apply, count = #files }
end

function M.offer(edit, encoding, done, moved, synchronous)
  local ok, review = pcall(M.prepare, edit, encoding, moved)
  if not ok then
    vim.notify(tostring(review), vim.log.levels.WARN)
    return false
  end
  local buf = api.nvim_create_buf(false, true)
  api.nvim_buf_set_lines(buf, 0, -1, false, review.diff)
  vim.bo[buf].filetype, vim.bo[buf].bufhidden, vim.bo[buf].modifiable = "diff", "wipe", false
  vim.b[buf].framework_panel = "review"
  local origin = api.nvim_get_current_win()
  vim.cmd("botright sbuffer " .. buf)
  local win = api.nvim_get_current_win()
  api.nvim_win_set_height(
    win,
    math.max(6, math.floor(vim.o.lines * vim.g.framework_settings["neovim.preview"] / 100))
  )
  vim.wo[win].winbar = ("Review %d file(s)    Enter apply to buffers    q cancel"):format(review.count)
  local function finish(accept)
    if api.nvim_win_is_valid(win) then
      api.nvim_win_close(win, true)
    end
    if api.nvim_win_is_valid(origin) then
      api.nvim_set_current_win(origin)
    end
    if not accept then
      return false
    end
    local applied, err = pcall(review.apply)
    if not applied then
      vim.notify(tostring(err), vim.log.levels.WARN)
    end
    if applied and done then
      done()
    end
    return applied
  end
  if synchronous then
    vim.cmd.redraw()
    return finish(vim.fn.confirm("Apply server edits to buffers?", "&Apply\n&Cancel", 2) == 1)
  end
  vim.keymap.set("n", "<CR>", function()
    finish(true)
  end, { buffer = buf, desc = "Review: Apply edits" })
  vim.keymap.set("n", "q", function()
    finish(false)
  end, { buffer = buf, desc = "Review: Cancel" })
  vim.keymap.set("n", "<Esc>", "q", { remap = true, buffer = buf, desc = "Review: Cancel" })
  return true
end
return M
