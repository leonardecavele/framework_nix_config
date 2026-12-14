-- Use the same interpreter for type checking and the program launched by DAP.
return function(root)
  local active = vim.env.VIRTUAL_ENV
  if active and vim.fn.executable(active .. "/bin/python") == 1 then
    return active .. "/bin/python"
  end
  -- DAP can launch before the language server attaches, or from a parent directory.
  root = root or vim.fs.root(0, vim.lsp.config.basedpyright.root_markers) or vim.fn.getcwd()
  local local_python = root .. "/.venv/bin/python"
  if vim.fn.executable(local_python) == 1 then
    return local_python
  end
  return vim.fn.exepath("python3")
end
