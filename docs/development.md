# De JetBrains à Neovim

Ouvrir Neovim depuis la racine du projet, **après** être entré dans son `nix-shell` et, pour Python, dans sa venv. L'éditeur, ses processus de compilation, les serveurs et les adaptateurs héritent alors du même environnement. Un nouveau panneau Zellij ouvre un nouveau shell : y réactiver l'environnement si nécessaire.

| Habitude IDE | Dans Neovim |
|---|---|
| Ouvrir un projet, chercher une classe, chercher partout | `nvim .`, `Espace ff` pour les fichiers, `Espace fs` pour les symboles LSP, `Espace fg` pour le texte avec ripgrep |
| Aller à la définition ou trouver les usages | Curseur sur l'identifiant, `gd` ou `grr`, puis `Ctrl+o` pour revenir |
| Renommer un symbole dans le projet | `Espace rn`, saisir le nom. Le serveur calcule les références selon leur portée. Enregistrer les buffers changés avec `:wall` puis vérifier `git diff` |
| Assistance à la saisie et imports | Commencer un nom, sélectionner avec `Ctrl+n/p`, accepter avec `Ctrl+y`. blink.cmp apporte la fenêtre de complétion et les signatures. Les imports et refactorings disponibles dépendent du serveur |
| Voir et corriger une erreur | `]d`, `[d`, `K` pour la documentation, `Espace ca` pour les corrections à cet endroit |
| Formater / lancer une compilation | `Espace fm` pour le fichier, `:!cmake --build build` ou `:!cargo build` pour compiler depuis le projet. Un panneau Zellij peut garder la sortie |
| Naviguer entre fichiers / restaurer une session | `Espace fb` pour les buffers. `:mksession! ~/devbook-session.vim` enregistre une session choisie. `nvim -S ~/devbook-session.vim` la reprend. L'historique undo est persistant |
| Inspecter un point d'arrêt | `Espace db`, puis `F5`. Les panneaux de débogage s'ouvrent à la connexion et se ferment à la fin |

**Premier exercice.** Dans l'un des exemples suivants, ouvrir le fichier principal, mettre le curseur sur l'appel à `doubled` (en C, `answer`), puis utiliser `gd`. Revenir avec `Ctrl+o`, renommer avec `Espace rn` et examiner les modifications des différents fichiers. Pour essayer sans modifier ton clone, copier le dossier d'exemple dans un répertoire de travail. [Référence des raccourcis](shortcuts.md)

## C et C++ : compilation réelle et projets 42

Depuis la racine du dépôt :

```bash
cd examples/c
nix-shell
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build build
./build/c-demo
./build/cpp-demo
nvim main.c
```

`nix-shell` lit le `shell.nix` voisin et expose ici, entre autres, les en-têtes zlib. `-S .` désigne les sources, `-B build` isole les fichiers produits, `Debug` conserve les symboles utiles à GDB. Les deux programmes doivent afficher `42`. Ouvrir `main.cpp` pour l'exemple C++.

L'option `CMAKE_EXPORT_COMPILE_COMMANDS` écrit `build/compile_commands.json`. clangd détecte le sous-dossier conventionnel `build`. Pour un répertoire différent, renseigner `CompileFlags: { CompilationDatabase: chemin }` dans le fichier `.clangd` du projet. Cette base décrit les options par fichier, notamment les `-I`, macros et standards.

Pour un projet 42 avec Make, ajouter `bear` uniquement au `nativeBuildInputs` du projet ou ouvrir `nix-shell -p bear gnumake gcc` si le projet utilise uniquement ces outils. Depuis sa racine, `bear -- make -B` capture les compilations dans `compile_commands.json` ; `-B` force Make à rejouer les recettes même sur un arbre déjà construit. Utiliser une cible appropriée du projet. Pour un tout petit exercice aux options uniformes, un `compile_flags.txt` contenant un argument par ligne suffit. Ouvrir Neovim dans ce même shell. Si un header manque, contrôler d'abord la commande réelle de compilation et la bibliothèque déclarée dans `buildInputs`.

## Rust : une seule toolchain par projet

```bash
cd examples/rust
nix-shell
rustup show active-toolchain
rustup component list --installed
cargo run --locked
cargo fmt --check
cargo clippy --locked -- -D warnings
cargo test --locked
nvim src/main.rs
```

Le paquet Nix `rustup` fournit les lanceurs. Le fichier `rust-toolchain.toml` sélectionne Rust 1.100.1 et demande les composants `rustfmt`, `clippy`, `rust-analyzer` et `rust-src`. Rustup télécharge la toolchain et ses composants lors de sa première utilisation. `show` vérifie la version effective et `component list` contrôle les composants locaux. `--locked` impose le Cargo.lock existant, `-D warnings` transforme les avertissements Clippy en erreurs. Cargo écrit le binaire de développement sous `target/debug/debug-demo`. Le shell d'exemple expose `pkg-config` et OpenSSL pour les crates natives.

Dans un autre projet, versionner son propre `rust-toolchain.toml` avec les composants requis. Pour diagnostiquer un LSP absent : `rust-analyzer --version` doit réussir depuis la racine Cargo, puis `:checkhealth vim.lsp` dans Neovim. Les sources de la bibliothèque standard servent à la navigation dans les types de Rust. Éviter de mélanger un deuxième `cargo`/compilateur système et les exécutables Rustup.

## Python : venv, types et corrections

```bash
cd examples/python
nix-shell
python3 -m venv .venv
source .venv/bin/activate
python main.py
basedpyright
ruff check .
ruff format --check .
nvim main.py
```

`venv` crée l'environnement privé au projet. `source` l'active pour l'éditeur et les outils enfants. Installer les dépendances éventuelles depuis le fichier verrouillé du projet dans cette venv. L'exemple type ses fonctions et ne demande aucune dépendance Python externe. BasedPyright analyse les types, les définitions et les références. Ruff analyse le style, fournit des corrections et effectue le formatage. Les paramètres du projet vont dans `pyproject.toml`. Pour tester une correction, ajouter `import os` inutilisé, placer le curseur sur l'import puis choisir la correction proposée avec `Espace ca`.

Le débogueur utilise l'interpréteur de la venv active, à défaut `.venv/bin/python` dans le projet, puis le Python système. Nix fournit séparément le processus adaptateur debugpy. Il n'est pas nécessaire de l'installer dans chaque venv.

## Déboguer un vrai programme

| Projet ouvert à sa racine | Point d'arrêt dans le fichier principal | À l'invite « Executable » |
|---|---|---|
| `examples/c`, fichier `main.c` | Ligne du `printf` | Chemin absolu de `build/c-demo` |
| `examples/c`, fichier `main.cpp` | Ligne du `std::cout` | Chemin absolu de `build/cpp-demo` |
| `examples/rust`, fichier `src/main.rs` | Ligne du `assert_eq!` | Chemin absolu de `target/debug/debug-demo` |
| `examples/python`, fichier `main.py` | Ligne du `assert value == 42` | Fichier courant lancé automatiquement |

Compiler les projets natifs avant `F5`. Sélectionner la ligne et poser un point d'arrêt avec `Espace db`, ou un point conditionnel avec `Espace dB` et l'expression `value == 42`. Au premier arrêt, `Scopes` montre les variables, `Stacks` la pile, `Watches` les expressions suivies. Dans `Watches`, taper `i`, saisir `value`, puis valider avec `Entrée`. La touche `e` édite une expression existante. `Espace de` inspecte directement celle sous le curseur. `F10` exécute la ligne suivante, `F11` entre dans la fonction. `Espace dq` termine. La console REPL est disponible avec `:lua require("dap").repl.open()`.

Le même adaptateur DAP intégré à GDB sert aux trois langages compilés. Vérifier `realpath build/c-demo` ou `realpath target/debug/debug-demo` pour obtenir le chemin exact demandé. Pour entrer réellement dans la fonction, poser le point sur la ligne de l'appel, avant son exécution. Le binaire de lancement, les symboles de debug et le répertoire courant doivent correspondre à la version des sources ouverte.

## Sous le capot

Nix installe les plugins et leurs dépendances. Aucun gestionnaire de téléchargement de plugins au démarrage. `nvim-lspconfig` fournit les définitions des serveurs, et Neovim 0.12 utilise `vim.lsp.config` et `vim.lsp.enable`. Tree-sitter colore C, C++, Rust, Python, Nix, Lua, Bash, JSON, YAML et TOML. Gitsigns indique les changements Git. fzf-lua est le seul sélecteur. nvim-dap pilote les adaptateurs et dap-ui gère leurs panneaux, avec nvim-nio comme dépendance.

| Langage | Serveurs / outils | Racine ou réglage à vérifier |
|---|---|---|
| C, C++ | clangd et son formateur clang-format | Base de compilation, `.clang-format` du projet |
| Rust | rust-analyzer, rustfmt, Clippy | `Cargo.toml`, toolchain, indexation achevée |
| Python | BasedPyright, Ruff | `pyproject.toml`, venv du projet |
| Nix | nixd, nixfmt | Canal Nix disponible dans le shell |
| Lua | lua-language-server, StyLua en ligne de commande | `.luarc.json` éventuel ; l'environnement fournit les API Neovim |
| Bash | bash-language-server, shfmt | Script identifié comme shell, Bash sur le PATH |

Pour identifier un problème, ouvrir le fichier puis lancer `:checkhealth vim.lsp`, `:set filetype?` et `:messages`. Pour voir les fichiers parcourus par la recherche, exécuter `fd --type f` à la racine. `rg -n doubled .` affiche les occurrences textuelles avec leurs lignes. Dans Vim, `Espace fg` lance cette recherche interactive. Les actions de refactoring accessibles varient selon le serveur et l'endroit du code.

## Docker

```bash
sudo docker version
sudo docker compose version
sudo docker run --rm hello-world
sudo lazydocker
```

Le socket active le démon à la demande. `version` vérifie client et serveur, `compose version` vérifie le plugin. `run --rm` récupère l'image de démonstration si nécessaire, lance le conteneur puis le supprime à sa sortie. Lazydocker utilise le même socket avec sudo. Le compte `leona` conserve ses groupes `wheel` et `networkmanager`.
