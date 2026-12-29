-- Exercise the full preflight before any reviewed buffer can change.
local api, fn = vim.api, vim.fn
local function check()
  local review = require("framework.review")
  local dir = fn.tempname() .. " é"
  fn.mkdir(dir, "p")
  local first, last = dir .. "/a.txt", dir .. "/z.txt"
  fn.writefile({ "éclair" }, first)
  fn.writefile({ "fin" }, last)
  local function replace(text)
    return {
      {
        newText = text,
        range = { start = { line = 0, character = 0 }, ["end"] = { line = 0, character = 1 } },
      },
    }
  end
  local a, z = vim.uri_from_fname(first), vim.uri_from_fname(last)
  local edit = { changes = { [a] = replace("É"), [z] = replace("F") } }
  local function prepare()
    return review.prepare(edit, "utf-16")
  end
  local staged = prepare()
  local left, right = fn.bufnr(first), fn.bufnr(last)
  assert(staged.count == 2 and left > 0 and right > 0)
  local function rejected()
    assert(not pcall(staged.apply), "Invalid target accepted")
    assert(not vim.bo[left].modified and fn.getbufline(left, 1)[1] == "éclair", "Partial edit")
  end
  -- A replacement with identical text but a different final newline is stale too.
  fn.writefile({ "fin" }, last .. ".new", "b")
  assert(fn.rename(last .. ".new", last) == 0)
  rejected()
  fn.writefile({ "fin" }, last)
  staged = prepare()
  api.nvim_buf_call(right, function()
    vim.cmd("edit!")
  end)
  rejected()
  staged = prepare()
  fn.setfperm(last, "r--r--r--")
  rejected()
  fn.setfperm(last, "rw-------")
  staged = prepare()
  fn.delete(last)
  rejected()
  fn.writefile({ "fin" }, last)
  staged = prepare()
  api.nvim_buf_set_lines(right, 0, -1, false, { "local" })
  rejected()
  assert(fn.getbufline(right, 1)[1] == "local")
  api.nvim_buf_call(right, function()
    vim.cmd("edit!")
  end)
  staged = prepare()
  edit.changes[a][1].newText = "unexpected"
  staged.apply()
  assert(fn.getbufline(left, 1)[1] == "Éclair" and fn.getbufline(right, 1)[1] == "Fin")
  assert(fn.readfile(first)[1] == "éclair" and fn.readfile(last)[1] == "fin")
  -- Servers may capitalize percent escapes in the old path after a move.
  local old, new = vim.uri_from_fname(dir .. "/old.txt"), vim.uri_from_fname(dir .. "/new.txt")
  fn.writefile({ "abc" }, vim.uri_to_fname(new))
  local escaped = old:gsub("%%%x%x", string.upper)
  local moved = review.prepare({ changes = { [escaped] = replace("X") } }, "utf-8", { old = old, new = new })
  moved.apply()
  assert(fn.getbufline(vim.uri_to_bufnr(new), 1)[1] == "Xbc")
  -- Quickfix follows a renamed buffer even if it now points to a different file.
  local replace_project = require("framework.replace")
  local original, alias = dir .. "/original.txt", dir .. "/alias.txt"
  fn.writefile({ "same line" }, original)
  local matches
  replace_project.search(dir, "same line", "change", "txt", ".", function(list)
    matches = list
  end)
  assert(vim.wait(5000, function()
    return matches ~= nil
  end) and #matches == 1)
  fn.setqflist({}, " ", { items = matches })
  local target = fn.getqflist()[1].bufnr
  fn.bufload(target)
  fn.writefile({ "same line" }, alias)
  api.nvim_buf_set_name(target, alias)
  assert(not replace_project.preview(fn.getqflist(), 1, 1), "Renamed quickfix target accepted")
  assert(not vim.bo[target].modified)
  assert(fn.delete(original) == 0 and vim.uv.fs_symlink(alias, original))
  assert(not replace_project.preview(matches, 1, 1), "Replacement followed an external symlink")
  print("Review: Unicode, missing, read-only, unsaved and immutable edits OK")
end
local ok, failure = xpcall(check, debug.traceback)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
