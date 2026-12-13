# De JetBrains à Neovim

Ouvrir Neovim à la racine du projet. Les quatre exemples se lancent dès la première connexion. Pour chaque exemple, repartir de la racine du dépôt dans un nouveau terminal.

**Environnement du projet.** Lorsqu’un projet a des dépendances natives, exécuter `nix-shell` après le `cd`, puis lancer les outils et `nvim` dans ce shell. Les trois `shell.nix` conservent zlib en C/C++, OpenSSL en Rust et SQLite en Python. Le premier accès peut récupérer ces dépendances depuis le cache Nix. Le shell ordinaire de Nix conserve l’éditeur système. `nix-shell --pure` isole les outils de compilation et peut masquer l’éditeur. Un nouveau panneau Zellij ouvre son propre shell.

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

## Affichage et navigation

Neovim garde une présentation claire avec Catppuccin Latte, le fond du terminal transparent, les menus et fenêtres flottantes opaques, une colonne rouge en position 80 et les signes Git et LSP dans la marge. Le repère ne limite pas la longueur des lignes. Le réglage de départ utilise une tabulation réelle de largeur quatre. Les règles du type de fichier et `.editorconfig` peuvent le remplacer. Vérifier avec `:verbose setlocal expandtab? shiftwidth? tabstop?`. La dernière position est restaurée à la réouverture d’un fichier ordinaire si elle reste valide. L’historique d’annulation survit à la fermeture.

- `Alt+f` ou `Espace pd` ouvre la première définition en lecture seule dans une fenêtre flottante. Répéter pour fermer. Pour naviguer dans les résultats, utiliser `gd`.
- `Espace td` affiche ou masque uniquement les messages de fin de ligne. Les signes, soulignements, sauts `[d` et `]d` et le détail avec `Ctrl+p` restent disponibles.
- `Espace tc` suspend l’ouverture automatique du menu Blink. `Alt+/` appelle encore les suggestions en insertion. Les deux réglages sont propres au processus Neovim et repartent activés au prochain lancement.

## Git

Un nouveau dépôt démarre sur `main`. Git ouvre `nvim` pour `git commit`. Saisir le message puis `:wq`. En cas de conflit, `git mergetool` lance `nvimdiff`. Vérifier le résultat dans le buffer de fusion, enregistrer puis contrôler `git diff --cached` et `git status`. Les sauvegardes éventuelles restent soumises aux réglages de Git. Pour connaître l’origine d’une valeur, utiliser par exemple `git config --show-origin --get core.editor`.

L’identité Git reste à définir dans sa configuration personnelle ou celle du dépôt. Les valeurs locales, les variables d’environnement et les paramètres de projet gardent leur priorité.

## Codex dans Neovim

`:Codex` ouvre le CLI dans une séparation verticale. À la première utilisation, suivre son authentification habituelle. Les identifiants restent gérés par le CLI. Aucune connexion au lancement de Neovim. Quitter avec `/quit` dans une session connectée. À la sortie normale, le panneau se ferme. En cas d’échec, lire le message puis fermer le terminal terminé.

| Commande | Touches | Contexte |
|---|---|---|
| `:Codex` | `Espace ac` | Conversation dans le projet. Avec une sélection, demande sa revue |
| `:CodexExplain` | `Espace ae` | Comprendre le code |
| `:CodexFix` | `Espace af` | Proposer une correction |
| `:CodexDoc` | `Espace ad` | Proposer une docstring ou un commentaire de documentation |
| `:CodexReview` | `Espace ar` | Examiner erreurs, risques et tests manquants |

Les quatre demandes ciblent le fichier enregistré. Pour cibler un passage, sélectionner avec `V` puis employer le raccourci, ou saisir par exemple `:12,24CodexExplain`. La plage couvre les lignes entières, même pour une sélection partielle. Le point de départ est la racine Git, à défaut le projet le plus proche identifié par Cargo, Python, CMake ou Make, puis le dossier du fichier ou le répertoire courant.

Le lanceur transmet le chemin et la plage au CLI, qui lit les fichiers sur disque. Un buffer modifié, illisible ou différent du disque bloque la demande contextualisée. Comparer les versions avant de relancer. La vérification a lieu au lancement, sans figer les fichiers pendant la conversation. La sélection oriente le modèle et ne limite pas son accès au seul texte sélectionné. Ne transmettre que des projets dont le partage est autorisé.

Le CLI démarre avec `--sandbox read-only`. Les règles d’approbation du CLI restent en vigueur. Examiner le diff proposé, reporter soi-même les changements retenus puis vérifier `git diff` et les tests. Aucune commande Lua n’applique un patch ou ne sauvegarde automatiquement le fichier.

## Compiler en C et C++ pour les projets de 42

```bash
cd examples/c
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build build
./build/c-demo
./build/cpp-demo
nvim main.c
```

`-S .` désigne les sources, `-B build` isole les fichiers produits, `Debug` conserve les symboles utiles à GDB. Les deux programmes doivent afficher `42`. Ouvrir `main.cpp` pour l'exemple C++.

L'option `CMAKE_EXPORT_COMPILE_COMMANDS` écrit `build/compile_commands.json`. clangd détecte le sous-dossier conventionnel `build`. Pour un répertoire différent, renseigner `CompileFlags: { CompilationDatabase: chemin }` dans le fichier `.clangd` du projet. Cette base décrit les options par fichier, notamment les `-I`, macros et standards.

Pour un projet 42 avec Make, Bear est déjà installé. Depuis la racine du projet, `bear -- make -B` capture les compilations dans `compile_commands.json`. L’option `-B` force Make à rejouer les recettes même sur un arbre déjà construit. Utiliser une cible appropriée du projet. Pour un tout petit exercice aux options uniformes, un `compile_flags.txt` contenant un argument par ligne suffit. Ouvrir Neovim dans ce même shell. Si un header manque, contrôler d'abord la commande réelle de compilation et la bibliothèque déclarée dans `buildInputs`.

## Rust avec Nixpkgs

```bash
cd examples/rust
rustc --version
cargo --version
rust-analyzer --version
test -r "$RUST_SRC_PATH/std/src/lib.rs"
cargo run --frozen
cargo fmt --check
cargo clippy --frozen -- -D warnings
cargo test --frozen
nvim src/main.rs
```

La publication du dépôt fournit Rust 1.99.1, Cargo, rustfmt, Clippy, rust-analyzer et les sources standard via `rustPlatform.rustLibSrc`. Neovim transmet `RUST_SRC_PATH` à rust-analyzer pour la navigation et utilise Clippy à l’enregistrement. `--frozen` interdit le réseau et les changements de `Cargo.lock`. L’exemple n’a aucune dépendance externe. Le binaire de développement se trouve dans `target/debug/debug-demo`.

**Autres projets.** Les exécutables Nixpkgs ne sélectionnent pas une version selon `rust-toolchain.toml`. Si un projet exige une version ou une cible différente, garder ses fichiers et fournir sa chaîne dans son environnement de développement. Pour un autre compilateur, adapter aussi `RUST_SRC_PATH` aux sources correspondantes. Les crates absentes du cache restent à récupérer, par exemple avec `cargo fetch --locked` dans un projet qui versionne `Cargo.lock`.

**Migration depuis Rustup.** Dans un nouveau terminal, `type -a rustc cargo rust-analyzer` permet de repérer des lanceurs personnels prioritaires dans `~/.cargo/bin`. Si nécessaire, ajuster le `PATH` personnel. Conserver les outils propres aux autres projets. Aucune commande Rustup n’est requise pour le système.

## Python, types et corrections

```bash
cd examples/python
python3 main.py
basedpyright
ruff check .
ruff format --check .
nvim main.py
```

L’exemple utilise uniquement la bibliothèque standard. Pour un projet avec des dépendances Python, créer une venv locale avec `python3 -m venv .venv` si nécessaire, puis l’activer avec `source .venv/bin/activate` et suivre le fichier de verrouillage du projet. Ouvrir l’éditeur dans ce terminal.

Utiliser `:PythonInfo` ou `Espace pi` pour voir l’interpréteur actuel sur la ligne de commande. Le chemin est recalculé à la demande. Si le serveur utilise encore un autre interpréteur, l’indication `restart BasedPyright` apparaît. Rouvrir Neovim depuis l’environnement voulu après un changement de venv. Activer une venv dans un autre shell ne change pas l’environnement d’un éditeur déjà ouvert.

BasedPyright et le débogueur choisissent dans l’ordre la venv active, `.venv/bin/python` à la racine du projet, puis le `python3` du `PATH`. Nix fournit séparément l’interpréteur de l’adaptateur debugpy. Il n’y a rien à ajouter à la venv pour déboguer.

BasedPyright analyse les types, les définitions et les références. Ruff analyse le style, fournit des corrections et effectue le formatage. Les paramètres du projet vont dans `pyproject.toml`. Pour tester une correction, ajouter `import os` inutilisé, placer le curseur sur l’import puis choisir la correction proposée avec `Espace ca`.

## Déboguer un vrai programme

| Projet ouvert à sa racine | Point d'arrêt dans le fichier principal | À l'invite « Executable » |
|---|---|---|
| `examples/c`, fichier `main.c` | Ligne du `printf` | Chemin absolu de `build/c-demo` |
| `examples/c`, fichier `main.cpp` | Ligne du `std::cout` | Chemin absolu de `build/cpp-demo` |
| `examples/rust`, fichier `src/main.rs` | Ligne du `assert_eq!` | Chemin absolu de `target/debug/debug-demo` |
| `examples/python`, fichier `main.py` | Ligne du `assert value == 42` | Fichier courant lancé automatiquement |

Compiler les projets natifs avant `F5`. Sélectionner la ligne et poser un point d'arrêt avec `Espace db`, ou un point conditionnel avec `Espace dB` et l'expression `value == 42`. Au premier arrêt, `Scopes` montre les variables, `Stacks` la pile, `Watches` les expressions suivies. Dans `Watches`, taper `i`, saisir `value`, puis valider avec `Entrée`. La touche `e` édite une expression existante. `Espace de` inspecte directement celle sous le curseur. `F10` exécute la ligne suivante, `F11` entre dans la fonction. `Espace dq` termine. La console REPL est disponible avec `:lua require("dap").repl.open()`.

Neovim utilise l’adaptateur DAP intégré à GDB en C et C++. Pour Rust, `rust-gdb` lance ce même débogueur avec les outils de visualisation des types Rust. Vérifier `realpath build/c-demo` ou `realpath target/debug/debug-demo` pour obtenir le chemin exact demandé. Pour entrer réellement dans la fonction, poser le point sur la ligne de l'appel, avant son exécution. Le binaire de lancement, les symboles de debug et le répertoire courant doivent correspondre à la version des sources ouverte.

## Sous le capot

Nix installe les plugins et leurs dépendances. blink.cmp utilise son moteur Lua sans téléchargement de binaire. Les dix parseurs Tree-sitter sont livrés avec l’éditeur. `nvim-lspconfig` fournit les définitions des serveurs, et Neovim 0.12 utilise `vim.lsp.config` et `vim.lsp.enable`. Tree-sitter colore C, C++, Rust, Python, Nix, Lua, Bash, JSON, YAML et TOML. Gitsigns indique les changements Git. fzf-lua est le seul sélecteur. nvim-dap pilote les adaptateurs et dap-ui gère leurs panneaux, avec nvim-nio comme dépendance.

| Langage | Serveurs / outils | Racine ou réglage à vérifier |
|---|---|---|
| C, C++ | clangd et son formateur clang-format | Base de compilation, `.clang-format` du projet |
| Rust | rust-analyzer, rustfmt, Clippy | `Cargo.toml`, `RUST_SRC_PATH`, indexation achevée |
| Python | BasedPyright, Ruff | `pyproject.toml`, venv éventuelle |
| Nix | nixd, nixfmt | Canal Nix disponible dans le shell |
| Lua | lua-language-server, StyLua en ligne de commande | `.luarc.json` éventuel ; l'environnement fournit les API Neovim |
| Bash | bash-language-server, ShellCheck, shfmt | Script identifié comme shell, Bash sur le PATH |

Pour identifier un problème, ouvrir le fichier puis lancer `:checkhealth vim.lsp`, `:set filetype?` et `:messages`. Pour voir les fichiers parcourus par la recherche, exécuter `fd --type f` à la racine. `rg -n doubled .` affiche les occurrences textuelles avec leurs lignes. Dans Neovim, `Espace fg` lance cette recherche interactive. Les actions de refactoring accessibles varient selon le serveur et l'endroit du code.

## Docker

```bash
sudo docker version
sudo docker compose version
sudo lazydocker
```

Le socket active le démon à la demande. `version` vérifie client et serveur, `compose version` vérifie le plugin. Le test facultatif `sudo docker run --rm hello-world` récupère l’image si nécessaire, lance le conteneur puis le supprime à sa sortie. Lazydocker utilise le même socket avec sudo. Le compte `leona` conserve ses groupes `wheel` et `networkmanager`.
