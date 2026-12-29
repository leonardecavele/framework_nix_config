-- Only an explicit Run selection may execute a package script.
local M = {}

-- Search all markers at each level, including the repository root itself.
local function find(start, names)
  local git = vim.fs.root(start, ".git")
  return vim.fs.find(names, { path = start, upward = true, stop = git and vim.fs.dirname(git) })[1]
end

function M.scripts(file)
  local package_file = find(file, "package.json")
  if not package_file then
    return {}
  end
  local root = vim.fs.dirname(package_file)
  local ok, manifest = pcall(function()
    return vim.json.decode(table.concat(vim.fn.readfile(package_file), "\n"))
  end)
  if not ok or type(manifest) ~= "table" or type(manifest.scripts) ~= "table" then
    return {}
  end
  local lock = {
    ["package-lock.json"] = "npm",
    ["npm-shrinkwrap.json"] = "npm",
    ["pnpm-lock.yaml"] = "pnpm",
    ["yarn.lock"] = "yarn",
    ["bun.lock"] = "bun",
    ["bun.lockb"] = "bun",
  }
  local manager = tostring(manifest.packageManager):match("^([%a]+)@")
  local lockfile = find(root, vim.tbl_keys(lock))
  local base = lockfile and vim.fs.dirname(lockfile)
  for path, name in pairs(lock) do
    if base and vim.uv.fs_stat(base .. "/" .. path) then
      if manager and manager ~= name then
        vim.notify("Ambiguous package manager. Check the lockfiles.", vim.log.levels.WARN)
        return {}
      end
      manager = name
    end
  end
  manager = manager or "npm"
  if not vim.list_contains({ "npm", "pnpm", "yarn", "bun" }, manager) or vim.fn.executable(manager) ~= 1 then
    vim.notify("Missing project package manager: " .. manager, vim.log.levels.WARN)
    return {}
  end
  local configs = {}
  for _, name in ipairs(vim.fn.sort(vim.tbl_keys(manifest.scripts))) do
    if
      type(name) == "string"
      and name:match("^[%w_][%w_.:-]*$")
      and type(manifest.scripts[name]) == "string"
    then
      table.insert(configs, {
        name = manager .. " run " .. name,
        type = "script",
        program = vim.fn.exepath(manager),
        args = { "run", name },
        cwd = root,
      })
    end
  end
  return configs
end

function M.prettier()
  local file = vim.api.nvim_buf_get_name(0)
  local cmd = find(file, "node_modules/.bin/prettier")
  if not cmd or vim.fn.executable(cmd) ~= 1 then
    return false
  end
  local lines = vim.api.nvim_buf_get_lines(0, 0, -1, false)
  local result = vim
    .system(
      { cmd, "--stdin-filepath", file },
      { cwd = vim.fs.dirname(file), stdin = table.concat(lines, "\n") .. "\n", text = true }
    )
    :wait(5000)
  if result.code ~= 0 then
    vim.notify(result.stderr or "Prettier failed", vim.log.levels.ERROR)
  else
    vim.api.nvim_buf_set_lines(
      0,
      0,
      -1,
      false,
      vim.split(result.stdout:gsub("\n$", ""), "\n", { plain = true })
    )
  end
  return true
end
return M
