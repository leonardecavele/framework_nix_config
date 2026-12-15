-- These checks must work offline, even before npm ci.
local go = vim.bo.filetype == "go"
local name = go and "gopls" or "ts_ls"
local function check()
  assert(go or vim.bo.filetype == "typescriptreact")
  assert(
    vim.wait(35000, function()
      local client = vim.lsp.get_clients({ bufnr = 0, name = name })[1]
      return client and client.initialized
    end),
    name .. " did not attach"
  )
  if go then
    assert(vim.fn.search("TestGreeting") > 0)
    local tests = require("framework.tests")
    for _, scope in ipairs({ "Nearest", "File", "Suite" }) do
      tests.start(scope)
      assert(tests.job and vim.wait(30000, function()
        return not tests.job
      end) and tests.code == 0, scope .. " failed")
    end
  else
    local scripts = require("framework.web").scripts(vim.api.nvim_buf_get_name(0))
    assert(#scripts == 3 and scripts[1].name == "npm run build")
    assert(scripts[1].cwd == vim.fn.getcwd() and scripts[1].args[1] == "run")
  end
end
local ok, failure = xpcall(check, debug.traceback)
if not ok then
  print(failure)
  vim.cmd("cquit 1")
end
print(name .. (go and " and Go test scopes OK" or " and Solid script discovery OK"))
vim.cmd("qa!")
