{ pkgs, ... }:
let
  debugPython = pkgs.python3.withPackages (ps: [ ps.debugpy ]);
in
{
  programs.neovim = {
    enable = true;
    defaultEditor = true;
    configure = {
      customLuaRC = ''
        vim.opt.runtimepath:prepend("${../config/nvim}")
        vim.g.framework_debug_python = "${debugPython}/bin/python"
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

  environment.systemPackages = with pkgs; [
    codex
    clang-tools
    basedpyright
    ruff
    nixd
    nixfmt
    lua-language-server
    stylua
    bash-language-server
    shellcheck
    shfmt
  ];
}
