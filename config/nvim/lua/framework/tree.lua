local M = {}
local edits = {}

-- Ask before the path changes. Offer the reference edits only after a successful move.
local function rename(event, before)
  local method = before and "workspace/willRenameFiles" or "workspace/didRenameFiles"
  local old, new = vim.uri_from_fname(event.source), vim.uri_from_fname(event.destination)
  local params = { files = { { oldUri = old, newUri = new } } }
  if before then
    edits[old] = {}
  end
  for _, client in ipairs(vim.lsp.get_clients({ method = method })) do
    if client.root_dir and vim.fs.relpath(client.root_dir, event.source) then
      if before then
        local response = client:request_sync(method, params, 2500)
        if not response or response.err then
          vim.notify(client.name .. " could not prepare reference updates", vim.log.levels.WARN)
        elseif type(response.result) == "table" then
          table.insert(edits[old], { edit = response.result, encoding = client.offset_encoding })
        end
      else
        client:notify(method, params)
      end
    end
  end
  if not before then
    local pending = edits[old] or {}
    edits[old] = nil
    -- Wait until Neo-tree has restored its window after the filesystem callback.
    vim.schedule(function()
      for _, change in ipairs(pending) do
        require("framework.review").offer(change.edit, change.encoding, nil, { old = old, new = new })
      end
    end)
  end
end

local function protect(command)
  return function(state)
    local file = state.tree:get_node():get_id()
    for _, buf in ipairs(vim.fn.getbufinfo({ bufmodified = 1 })) do
      if vim.bo[buf.bufnr].buftype == "" and (buf.name == file or vim.fs.relpath(file, buf.name)) then
        return vim.notify("Save changes in " .. buf.name .. " first", vim.log.levels.WARN)
      end
    end
    require("neo-tree.sources.filesystem.commands")[command](state)
  end
end

require("neo-tree").setup({
  sources = { "filesystem" },
  close_if_last_window = true,
  use_default_mappings = false,
  enable_diagnostics = false,
  default_component_configs = {
    indent = { with_expanders = true, expander_closed = ">", expander_expanded = "-", with_markers = false },
    name = { trailing_slash = true },
    modified = { symbol = "+" },
    git_status = {
      symbols = {
        added = "A",
        deleted = "D",
        modified = "M",
        renamed = "R",
        untracked = "?",
        ignored = "!",
        unstaged = "",
        staged = "+",
        conflict = "U",
      },
    },
  },
  renderers = {
    directory = { { "indent" }, { "name" }, { "git_status" } },
    file = { { "indent" }, { "name" }, { "modified" }, { "git_status" } },
  },
  window = {
    width = vim.g.framework_settings["neovim.treeWidth"],
    position = "left",
    mappings = {
      ["<cr>"] = "open",
      ["<2-LeftMouse>"] = "open",
      l = "open",
      h = "close_node",
      a = "add",
      A = "add_directory",
      r = protect("rename"),
      m = protect("move"),
      c = "copy",
      d = protect("delete"),
      R = "refresh",
      H = "toggle_hidden",
      s = "open_vsplit",
      S = "open_split",
      q = "close_window",
      ["?"] = "show_help",
    },
  },
  filesystem = {
    bind_to_cwd = false,
    follow_current_file = { enabled = vim.g.framework_settings["neovim.follow"] },
    hijack_netrw_behavior = "disabled",
  },
  event_handlers = {
    {
      event = "before_file_move",
      handler = function(e)
        rename(e, true)
      end,
    },
    {
      event = "before_file_rename",
      handler = function(e)
        rename(e, true)
      end,
    },
    {
      event = "file_moved",
      handler = function(e)
        rename(e, false)
      end,
    },
    {
      event = "file_renamed",
      handler = function(e)
        rename(e, false)
      end,
    },
  },
})

function M.toggle(dir)
  require("neo-tree.command").execute({
    source = "filesystem",
    position = "left",
    toggle = not dir,
    dir = dir or require("framework.project").root(),
    reveal = not dir and vim.bo.buftype == "",
  })
end
return M
