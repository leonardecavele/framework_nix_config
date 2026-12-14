-- Only edit a temporary working tree. Never stage or commit in the user's repository.
local api, fn = vim.api, vim.fn
local function wait(label, condition)
  assert(vim.wait(10000, condition, 50), label)
end

local function check()
  vim.o.columns, vim.o.lines = 150, 45
  local root = fn.tempname()
  fn.mkdir(root .. "/a", "p")
  fn.mkdir(root .. "/b")
  vim.cmd.tcd(root)
  local function git(...)
    local r = vim.system({ "git", "-C", root, ... }, { text = true }):wait(10000)
    assert(r.code == 0, r.stderr)
    return vim.trim(r.stdout)
  end
  git("init", "--quiet", "-b", "main")
  local a, b = root .. "/a/src.txt", root .. "/b/src.txt"
  fn.writefile({ "é ID1 ID2" }, a)
  fn.writefile({ "id3" }, b)
  fn.writefile({ "ignored.txt" }, root .. "/.gitignore")
  fn.writefile({ "ID8" }, root .. "/ignored.txt")
  git("config", "user.name", "Test")
  git("config", "user.email", "test@example.invalid")
  git("add", ".gitignore", "a/src.txt", "b/src.txt")
  git("commit", "-qm", "Fixture")

  vim.cmd.edit(a)
  local buf = api.nvim_get_current_buf()
  assert(require("framework.project").root() == root)
  vim.cmd.tcd(root .. "/a")
  local fzf, seen = package.loaded["fzf-lua"], {}
  package.loaded["fzf-lua"] = {
    files = function(opts)
      seen.files = opts.cwd
    end,
    live_grep = function(opts)
      seen.grep = opts.cwd
    end,
  }
  for _, key in ipairs({ " ff", " fg" }) do
    fn.maparg(key, "n", false, true).callback()
  end
  package.loaded["fzf-lua"] = fzf
  assert(seen.files == root and seen.grep == root, "Fzf searched only the current subdirectory")
  vim.cmd.tcd(root)
  vim.cmd.vsplit(b)
  local other = api.nvim_get_current_buf()
  local tabs = require("framework.buffers")
  assert(tabs.line():find("a/src.txt") and tabs.line():find("b/src.txt"))
  tabs.click(buf, 1, "l")
  assert(api.nvim_get_current_buf() == buf)
  vim.cmd.Project()
  wait("Neo-tree", function()
    return vim.bo.filetype == "neo-tree"
      and table.concat(api.nvim_buf_get_lines(0, 0, -1, false)):find("src.txt")
  end)
  local fs = require("neo-tree.sources.filesystem.lib.fs_actions")
  local inputs = require("neo-tree.ui.inputs")
  local input, confirm = inputs.input, inputs.confirm
  local created, renamed = root .. "/new.txt", root .. "/renamed.txt"
  inputs.input = function(_, _, cb)
    cb(created)
  end
  fs.create_node(root, nil, "")
  wait("create", function()
    return fn.filereadable(created) == 1
  end)
  inputs.input = function(_, _, cb)
    cb("renamed.txt")
  end
  fs.rename_node(created)
  wait("rename", function()
    return fn.filereadable(renamed) == 1
  end)
  fs.copy_node(renamed, created, nil, "")
  wait("copy", function()
    return fn.filereadable(created) == 1
  end)
  fs.move_node(created, root .. "/a/moved.txt", nil, "")
  wait("move", function()
    return fn.filereadable(root .. "/a/moved.txt") == 1
  end)
  local asked
  inputs.confirm = function(_, cb)
    asked = true
    cb(false)
  end
  fs.delete_node(renamed)
  assert(asked and fn.filereadable(renamed) == 1)
  inputs.input, inputs.confirm = input, confirm
  vim.cmd.FocusCode()
  assert(#api.nvim_tabpage_list_wins(0) == 2, "Source splits lost")
  tabs.click(other, 1, "l")
  api.nvim_set_current_line("unsaved")
  tabs.click(other, 1, "m")
  assert(api.nvim_buf_is_valid(other) and tabs.line():find("src.txt +", 1, true))

  local replace = require("framework.replace")
  -- One line can expand to megabytes of duplicate quickfix text, even below 5000 hits.
  local notify, warning = vim.notify, nil
  fn.writefile({ string.rep("x", 3000) }, root .. "/large.txt")
  vim.notify = function(message)
    if tostring(message):find("Narrow the search", 1, true) then
      warning = true
    else
      notify(message)
    end
  end
  replace.search(root, "x", "y", "txt", ".", function()
    error("Oversized preview accepted")
  end)
  wait("preview size limit", function()
    return warning
  end)
  vim.notify = notify
  fn.delete(root .. "/large.txt")
  -- Simulate a pipe error after rg has already returned a valid prefix.
  local system, partial, aborted = vim.system, false, false
  vim.system = function(_, opts, done)
    opts.stdout("broken search stream")
    done({ code = 0, signal = 0 })
  end
  vim.notify = function(message)
    aborted = message == "broken search stream"
  end
  replace.search(root, "x", "y", "txt", ".", function()
    partial = true
  end)
  vim.system = system
  wait("read error", function()
    return aborted
  end)
  vim.notify = notify
  assert(not partial, "Published an incomplete search")
  local matches
  replace.search(root, "(?i)id([0-9])", "item$1", "txt", ".", function(list)
    matches = list
  end)
  wait("regex, case and Git ignores", function()
    return matches and #matches == 3
  end)
  assert(not replace.preview(matches, 1, 3) and vim.bo.modified)
  vim.cmd("edit!")
  local function key(k)
    fn.maparg(k, "n", false, true).callback()
  end
  local prompt = fn.input
  local replies = { "ID", "test", "txt", "a" }
  fn.input = function()
    return table.remove(replies, 1)
  end
  vim.cmd.ProjectReplace()
  fn.input = prompt
  wait("directory filter", function()
    return vim.bo.filetype == "qf" and #fn.getqflist() == 2
  end)
  key("r")
  local diff = table.concat(api.nvim_buf_get_lines(0, 0, -1, false), "\n")
  assert(diff:find("test1 ID2", 1, true), diff)
  key("q")
  vim.cmd.cclose()
  fn.setqflist({}, " ", { context = "framework_replace", items = matches })
  vim.cmd.FindResults()
  key("R")
  assert(vim.b.framework_panel == "review")
  key("q")
  assert(not vim.bo[buf].modified and not vim.bo[other].modified)
  key("R")
  fn.writefile({ "external" }, b)
  key("<CR>")
  assert(not vim.bo[buf].modified and not vim.bo[other].modified and fn.readfile(b)[1] == "external")
  fn.writefile({ "id3" }, b)
  vim.cmd.cclose()
  assert(replace.preview(matches, 1, 3))
  key("<CR>")
  assert(fn.getbufline(buf, 1)[1] == "é item1 item2" and fn.getbufline(other, 1)[1] == "item3")
  assert(fn.readfile(a)[1] == "é ID1 ID2")
  api.nvim_buf_call(buf, function()
    vim.cmd("edit!")
  end)

  local count = #api.nvim_tabpage_list_wins(0)
  require("framework.terminal").toggle("framework_shell", { root .. "/missing" }, root)
  assert(#api.nvim_tabpage_list_wins(0) == count and not vim.t.framework_shell)
  vim.cmd.Terminal()
  vim.cmd.stopinsert()
  local term = api.nvim_get_current_buf()
  local job = vim.bo.channel
  assert(vim.bo.buftype == "terminal" and not tabs.line():find("term://", 1, true))
  api.nvim_chan_send(job, "printf 'inside=%s\\n' \"$PWD\"\r")
  wait("terminal cwd", function()
    return table.concat(api.nvim_buf_get_lines(term, 0, -1, false)):find("inside=" .. root, 1, true)
  end)
  vim.cmd.Terminal()
  vim.cmd.Terminal()
  vim.cmd.stopinsert()
  assert(api.nvim_get_current_buf() == term and vim.bo.channel == job)
  api.nvim_chan_send(job, "exit\r")
  wait("shell did not exit", function()
    return not api.nvim_buf_is_valid(term)
  end)
  assert(not vim.t.framework_shell[root], "Exited session still cached")
  local lg = fn.tempname()
  fn.writefile({ "disableStartupPopups: true", "git:", "  autoFetch: false" }, lg)
  vim.env.LG_CONFIG_FILE = lg
  vim.cmd.GitPanel()
  vim.cmd.stopinsert()
  local gitbuf = api.nvim_get_current_buf()
  assert(vim.b.framework_panel == "framework_git")
  local function rendered(label)
    return table.concat(api.nvim_buf_get_lines(gitbuf, 0, -1, false)):find(label, 1, true)
  end
  local function send(keys)
    api.nvim_chan_send(vim.bo[gitbuf].channel, keys)
  end
  wait("Lazygit did not render", function()
    return rendered("moved.txt")
  end)
  send("a")
  wait("Lazygit failed to stage", function()
    return git("diff", "--cached", "--name-only"):find("moved.txt")
  end)
  send("c")
  wait("Missing commit dialog", function()
    return rendered("summary") or rendered("Summary")
  end)
  send("Local commit\r")
  wait("Lazygit did not commit", function()
    return git("log", "-1", "--format=%s") == "Local commit"
  end)
  fn.writefile({ "updated outside editor" }, a)
  send("q")
  wait("Git refresh", function()
    return fn.getbufline(buf, 1)[1] == "updated outside editor"
  end)
  assert(vim.bo[other].modified and fn.getbufline(other, 1)[1] == "item3")
  assert(vim.v.errmsg == "", vim.v.errmsg)
  print("Workspace: tabs, tree, Git, replace, dirty buffers and terminal OK")
end
local ok, failure = xpcall(check, debug.traceback)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
else
  vim.cmd("qa!")
end
