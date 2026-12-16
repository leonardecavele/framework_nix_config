{
  prefs,
  generated,
  lib,
  pkgs,
  ...
}:
let
  # Keep local project files, editor state and symlinks out of the store.
  runtime = lib.cleanSourceWith {
    src = ../config/nvim;
    filter =
      path: type:
      let
        name = builtins.baseNameOf path;
      in
      (
        type == "directory"
        && builtins.elem name [
          "lua"
          "framework"
        ]
      )
      || (type == "regular" && lib.hasSuffix ".lua" name);
  };
  debugPython = pkgs.python3.withPackages (ps: [ ps.debugpy ]);
in
{
  programs.neovim = {
    enable = true;
    defaultEditor = true;
    configure = {
      customLuaRC = ''
        vim.opt.runtimepath:prepend("${runtime}")
        vim.g.framework_debug_python = "${debugPython}/bin/python"
        vim.g.framework_native_keys = "${generated}/native.json"
        vim.g.framework_settings = vim.json.decode(table.concat(vim.fn.readfile("${generated}/settings.json"))).values
        vim.g.framework_palette = vim.json.decode(table.concat(vim.fn.readfile("${generated}/palette.json")))
        require("framework")
      '';
      packages.framework.start = with pkgs.vimPlugins; [
        catppuccin-nvim
        nvim-lspconfig
        blink-cmp
        fzf-lua
        gitsigns-nvim
        neo-tree-nvim
        trouble-nvim
        aerial-nvim
        nvim-dap
        nvim-dap-ui
        (nvim-treesitter.withPlugins (
          p: with p; [
            c
            cpp
            rust
            python
            go
            javascript
            typescript
            tsx
            html
            css
            bash
            lua
            nix
            toml
            json
            yaml
          ]
        ))
      ];
    };
  };

  environment.systemPackages =
    with pkgs;
    [
      nixd
      nixfmt
      lua-language-server
      stylua
      bash-language-server
      shellcheck
      shfmt
    ]
    ++ lib.optional prefs."development.codex" codex
    ++ lib.optional prefs."development.clang" clang-tools
    ++ lib.optionals prefs."development.python" [
      basedpyright
      ruff
    ];
}
