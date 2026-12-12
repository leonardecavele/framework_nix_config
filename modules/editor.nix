{ pkgs, ... }:
let
  debugPython = pkgs.python3.withPackages (ps: [ ps.debugpy ]);
in
{
  programs.neovim = {
    enable = true;
    defaultEditor = true;
    vimAlias = true;
    configure = {
      customLuaRC = ''
        vim.opt.runtimepath:prepend("${../config/nvim}")
        vim.g.devbook_debug_python = "${debugPython}/bin/python"
        require("devbook")
      '';
      packages.devbook.start = with pkgs.vimPlugins; [
        nvim-lspconfig
        blink-cmp
        fzf-lua
        gitsigns-nvim
        nvim-dap
        nvim-dap-ui
        nvim-nio
        (nvim-treesitter.withPlugins (p: with p; [
          c cpp rust python bash lua nix toml json yaml
        ]))
      ];
    };
  };

  environment.systemPackages = with pkgs; [
    clang-tools basedpyright ruff nixd nixfmt lua-language-server stylua
    bash-language-server shellcheck shfmt
  ];
}
