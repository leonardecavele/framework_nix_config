local M = {}
local lsp, api = vim.lsp, vim.api

local function execute(choice, buf)
  local client, action = choice.client, choice.action
  if not action.edit and action.data and client:supports_method("codeAction/resolve", buf) then
    local reply = client:request_sync("codeAction/resolve", action, 5000, buf)
    if not reply or reply.err then
      return vim.notify("Cannot resolve " .. action.title, vim.log.levels.WARN)
    end
    action = reply.result
  end
  local function command()
    if action.command then
      client:exec_cmd(type(action.command) == "table" and action.command or action, { bufnr = buf })
    end
  end
  if action.edit then
    require("framework.review").offer(action.edit, client.offset_encoding, command)
  elseif
    action.command
    and vim.fn.confirm(action.title .. "\nServer command without an edit preview. Run?", "&Run\n&Cancel", 2)
      == 1
  then
    command()
  end
end

function M.select(only)
  local buf, win = api.nvim_get_current_buf(), api.nvim_get_current_win()
  local selection
  if vim.fn.mode():match("[vV]") then
    local a, b = vim.fn.getpos("v"), vim.fn.getpos(".")
    if a[2] > b[2] or (a[2] == b[2] and a[3] > b[3]) then
      a, b = b, a
    end
    if vim.fn.mode() == "V" then
      a[3], b[3] = 1, math.max(1, #vim.fn.getline(b[2]))
    end
    selection = { { a[2], a[3] - 1 }, { b[2], b[3] - 1 } }
    vim.cmd.normal({ args = { vim.keycode("<Esc>") }, bang = true })
  end
  local tick = api.nvim_buf_get_changedtick(buf)
  lsp.buf_request_all(buf, "textDocument/codeAction", function(client)
    local p = selection
        and lsp.util.make_given_range_params(selection[1], selection[2], buf, client.offset_encoding)
      or lsp.util.make_range_params(win, client.offset_encoding)
    local diagnostics = {}
    for _, d in ipairs(vim.diagnostic.get(buf, { lnum = p.range.start.line })) do
      local data = d.user_data and d.user_data.lsp
      local provider = client.server_capabilities.diagnosticProvider
      local pull = type(provider) == "table" and provider.identifier or nil
      if
        data
        and (
          d.namespace == lsp.diagnostic.get_namespace(client.id)
          or d.namespace == lsp.diagnostic.get_namespace(client.id, true, pull)
        )
      then
        table.insert(diagnostics, data)
      end
    end
    p.context = { diagnostics = diagnostics, only = only, triggerKind = 1 }
    return p
  end, function(results)
    local choices = {}
    for id, response in pairs(results) do
      for _, a in ipairs(response.result or {}) do
        if not a.disabled then
          table.insert(choices, { action = a, client = lsp.get_client_by_id(id) })
        end
      end
    end
    if #choices == 0 then
      return vim.notify("No matching language-server action here")
    end
    vim.ui.select(choices, {
      prompt = "Code actions",
      format_item = function(c)
        return c.client.name .. " | " .. c.action.title
      end,
    }, function(choice)
      if not choice then
        return
      end
      if not api.nvim_buf_is_loaded(buf) or tick ~= api.nvim_buf_get_changedtick(buf) then
        return vim.notify("Source changed. Request the action again.", vim.log.levels.WARN)
      end
      execute(choice, buf)
    end)
  end)
end
return M
