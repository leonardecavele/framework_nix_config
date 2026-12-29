# De JetBrains à Neovim

Ouvrir Neovim à la racine du projet. Les outils sont fournis par NixOS. SolidJS demande les dépendances du projet au premier usage. Pour chaque exemple, repartir de la racine du dépôt dans un nouveau terminal.

**Environnement du projet.** Lorsqu’un projet a des dépendances natives, exécuter `nix-shell` après le `cd`, puis lancer les outils et `nvim` dans ce shell. Les `shell.nix` existants conservent zlib en C/C++, OpenSSL en Rust et SQLite en Python. Le premier accès peut récupérer ces dépendances depuis le cache Nix. Le shell ordinaire de Nix conserve l’éditeur système. `nix-shell --pure` isole les outils de compilation et peut masquer l’éditeur. Un nouveau panneau Zellij ouvre son propre shell.

| Habitude IDE | Dans Neovim |
|---|---|
| Ouvrir un projet, chercher une classe, chercher partout | `nvim .`, `Espace ff` pour les fichiers, `Espace fs` pour les symboles LSP, `Espace fg` pour le texte avec ripgrep |
| Aller à la définition ou trouver les usages | Curseur sur l'identifiant, `gd` ou `grr`, puis `Ctrl+o` pour revenir |
| Renommer un symbole dans le projet | `Espace rn`, saisir le nom. Le serveur calcule les références selon leur portée. Examiner le diff, accepter avec `Entrée` ou annuler avec `q`. Enregistrer les fichiers voulus, puis vérifier `git diff` |
| Assistance à la saisie et imports | Commencer un nom, sélectionner avec `Ctrl+n/p`, accepter avec `Ctrl+y`. blink.cmp apporte la fenêtre de complétion et les signatures. Les imports et refactorings disponibles dépendent du serveur |
| Voir et corriger une erreur | `]d`, `[d`, `K` pour la documentation, `Espace ca` pour les corrections à cet endroit |
| Formater / lancer une compilation | `Espace fm` pour le fichier, `:!cmake --build build` ou `:!cargo build` pour compiler depuis le projet. Un panneau Zellij peut garder la sortie |
| Naviguer entre fichiers / restaurer une session | `Espace fb` pour les buffers. `:mksession! ~/framework-session.vim` enregistre une session choisie. `nvim -S ~/framework-session.vim` la reprend. L'historique undo est persistant |
| Inspecter un point d'arrêt | `Espace db`, puis `F5`. Les panneaux de débogage s'ouvrent à la connexion et se ferment à la fin |

**Premier exercice.** Dans l'un des exemples suivants, ouvrir le fichier principal, mettre le curseur sur l'appel à `doubled` (en C, `answer`), puis utiliser `gd`. Revenir avec `Ctrl+o`, renommer avec `Espace rn` et examiner les modifications des différents fichiers. Pour essayer sans modifier ton clone, copier le dossier d'exemple dans un répertoire de travail. [Référence des raccourcis](shortcuts.md)

## Affichage et navigation

Neovim garde une présentation claire avec Catppuccin Latte, le fond du terminal transparent, les menus et fenêtres flottantes opaques, une colonne rouge en position 80 et les signes Git et LSP dans la marge. Le repère ne limite pas la longueur des lignes. Le réglage de départ utilise une tabulation réelle de largeur quatre. Les règles du type de fichier et `.editorconfig` peuvent le remplacer. Vérifier avec `:verbose setlocal expandtab? shiftwidth? tabstop?`. La dernière position est restaurée à la réouverture d’un fichier ordinaire si elle reste valide. L’historique d’annulation survit à la fermeture.

- `Alt+f` ou `Espace pd` ouvre la première définition en lecture seule dans une fenêtre flottante. Répéter pour fermer. Pour naviguer dans les résultats, utiliser `gd`.
- `Espace td` affiche ou masque uniquement les messages de fin de ligne. Les signes, soulignements, sauts `[d` et `]d` et le détail avec `Ctrl+p` restent disponibles.
- `Espace tc` suspend l’ouverture automatique du menu Blink. `Alt+/` appelle encore les suggestions en insertion. Les deux réglages sont propres au processus Neovim et repartent activés au prochain lancement.

## Travailler dans un projet

`nvim .` ouvre le dossier à gauche. Ouvrir directement un fichier conserve l’éditeur seul. `Alt+1` révèle le fichier courant et les lettres de statut Git. La recherche de racine remonte au premier marqueur de projet (`.git`, `Cargo.toml`, `pyproject.toml`, `CMakeLists.txt` ou `Makefile`). Sans marqueur, le répertoire du fichier sert de point de départ. Les recherches de fichiers et de texte, le terminal et le remplacement partent de cette racine, même après un changement de répertoire. Lazygit et Codex préfèrent le dépôt Git englobant. Les serveurs gardent leurs propres règles de racine.

- Dans l’arbre, double cliquer ou appuyer sur `Entrée`. Utiliser `?` pour retrouver les opérations. Enregistrer les fichiers concernés avant de les déplacer. Neo-tree demande confirmation avant suppression. Pour les serveurs compatibles, Neovim demande les changements de références avant le déplacement et signale le nouveau chemin ensuite. L’aperçu porte sur les références. Annuler cet aperçu laisse le nouveau chemin en place. Attendre la fin de l’indexation avant un déplacement, en particulier avec rust-analyzer. Si le serveur ne répond pas ou si aucun aperçu ne s’ouvre, vérifier les imports et lancer la commande de contrôle du projet.
- La barre supérieure montre les fichiers ouverts, le chemin des homonymes et `+` pour les modifications. `[b` et `]b` changent de fichier. Les numéros représentent les vraies pages Vim, toujours accessibles avec `gt` et `gT`. `Espace bd` ne ferme ni un fichier modifié ni sa séparation. Les panneaux, terminaux et buffers internes sont exclus.
- `Alt+6` regroupe par fichier et gravité les diagnostics reçus par Neovim. `Espace ob` limite le panneau au buffer. La couverture dépend du serveur et des fichiers chargés. Pour vérifier tout le projet, utiliser aussi ses commandes de compilation, de lint ou de test. `Alt+7` suit les symboles du fichier via le LSP puis Tree-sitter. `Alt+3` rouvre la liste quickfix, par exemple après `grr` avec plusieurs références.
- `Alt+F12` bascule le shell natif ouvert à la racine. Il hérite de l’environnement de Neovim. Sa sortie et son état restent disponibles dans la même page Vim, par projet, sans second Zellij. `Espace oz` masque les outils en gardant les fenêtres de code.

## Refactoriser et remplacer

Pour renommer une déclaration, employer `Shift+F6` ou `Espace rn`. Pour transformer une expression, la sélectionner puis demander `Espace cr`. `Espace ca` inclut les corrections rapides, `Espace ci` demande les actions sur les imports et les corrections globales. La liste vient du serveur, selon la position, la sélection, la version, les diagnostics et l’index.

| Langage | Navigation et renommage | Actions et limites | Formatage | Tests et débogage |
|---|---|---|---|---|
| C | clangd, usages et renommage avec en-têtes | Extraction de sous-expression en variable observée. Corrections d’inclusions selon les diagnostics. Aucune garantie d’extraction de fonction ou d’inlining. | clangd, règles clang-format | CTest et GDB |
| C++ | clangd avec base de compilation | Extraction de variable et de fonction observée, actions `using` contextuelles. Aucune garantie d’inlining. | clangd, règles clang-format | CTest et GDB |
| Rust | rust-analyzer, navigation dans les sources de la bibliothèque standard | Extraction de variable et de fonction, conversion de chemin en `use`. Inlining de variable et imports selon les propositions de l’analyseur. | rustfmt via le serveur | Cargo, libtest et rust-gdb |
| Python | BasedPyright avec l’interpréteur du projet | Ruff propose le tri, la correction globale et la suppression d’imports inutilisés (F401). Pas d’extraction ou d’inlining garantis avec ces serveurs. | Ruff | pytest et debugpy |
| Go | gopls au niveau du module | Corrections, organisation des imports et transformations proposées à l’emplacement | gopls, gofmt en ligne de commande | `go test`, Delve |
| JS, TS, TSX | ts_ls, version de projet quand fournie | Actions TypeScript, scripts déclarés du projet | Prettier local si disponible, sinon serveur | Scripts du projet, aucun débogueur JS ajouté |
| HTML, CSS, JSON | Serveurs VS Code extraits | Diagnostics, complétion, navigation selon les capacités du serveur | Formateur de projet ou serveur | Scripts du projet |
| Lua, Nix, Bash | lua-language-server, nixd, bash-language-server | Utiliser les actions et capacités annoncées dans le buffer. Aucun adaptateur de test dédié. | Serveur Lua, nixfmt, shfmt | Shell du projet |

**Aperçu.** Les renommages et les actions qui renvoient des éditions de texte locales affichent les fichiers et les lignes avant/après. `q` annule, `Entrée` applique en mémoire. Si le fichier source change de nom ou de contenu avant la réponse du serveur, relancer le renommage. Les fichiers non enregistrés, obsolètes, en lecture seule ou différents du disque bloquent le lot. Avant d’appliquer le lot, Neovim revérifie le texte, la version du buffer, l’identité et les métadonnées des fichiers. Si un outil réécrit un fichier ou si le buffer a été rechargé, refaire l’aperçu. Examiner les buffers modifiés avec `:ls`, puis enregistrer ceux voulus avec `:w`. `:wall` enregistre aussi les modifications sans rapport. La complétion, le formatage du buffer et les actions internes des serveurs n’offrent pas ce diff. Une commande opaque demande confirmation. Une requête serveur `workspace/applyEdit` affiche le diff avec confirmation immédiate. Les opérations de création, suppression ou renommage de ressources LSP et les éditions séquentielles du même fichier ne passent pas dans cet aperçu.

**Remplacement textuel.** Utiliser `Espace fr` pour une expression régulière ripgrep. La casse est significative, `(?i)` l’ignore. Exemple pour inverser deux mots, chercher `(alpha) (beta)` et proposer `$2 $1`. Filtrer par type ripgrep (`rust`, `py`, `cpp`…) et sous-dossier. Les règles d’exclusion Git sont respectées par défaut. La recherche est limitée aux fichiers de 2 Mio au plus, aux résultats UTF-8 et à 5 000 correspondances. Le flux JSON et le texte cumulé des aperçus ont chacun un plafond de 8 Mio. Si une limite est atteinte ou si la lecture échoue, réduire le périmètre et relancer la recherche. La liste quickfix montre chaque proposition. Choisir `r` sur une ligne ou une sélection visuelle, `R` pour l’ensemble, puis vérifier le diff avant confirmation. Relancer la recherche après une modification ou un déplacement. Neovim refuse un résultat dont le fichier ou le numéro de ligne a changé, ou dont le chemin est devenu un lien symbolique. `Espace fg` reste la recherche ordinaire de fzf-lua.

## Exécuter et déboguer

`Shift+F10` exécute sans débogueur. `Shift+F9` envoie la même configuration à nvim-dap. Choisir le script courant en Python ou un exécutable déjà compilé en C, C++ ou Rust. Pour conserver plusieurs choix par projet, utiliser `.vscode/launch.json`. Le sélecteur remonte depuis le fichier jusqu’à la racine Git. Exemple pour `examples/c`, après la configuration CMake décrite plus bas.

```json
{
  "version": "0.2.0",
  "configurations": [{
    "name": "C demo",
    "type": "gdb",
    "request": "launch",
    "program": "${workspaceFolder}/build/c-demo",
    "cwd": "${workspaceFolder}",
    "args": [],
    "env": { "DEMO_MODE": "local" },
    "preLaunchTask": "Build demo"
  }]
}
```

La tâche facultative correspondante se place dans `.vscode/tasks.json`.

```json
{
  "version": "2.0.0",
  "tasks": [{
    "label": "Build demo",
    "type": "process",
    "command": "cmake",
    "args": ["--build", "build"]
  }]
}
```

- Types pris en charge par le sélecteur, `gdb`, `rust-gdb`, `python` et `debugpy`, en mode `launch`. Python accepte aussi `module`. Les variables reconnues sont `${workspaceFolder}`, `${file}`, `${fileDirname}`, `${fileBasename}`, `${fileBasenameNoExtension}` et `${env:NOM}`. Passer les arguments dans un tableau. Seules les tâches autonomes de type `process` sont prises en charge, avec `options.cwd` et `options.env` facultatifs. Pas de chaînes de tâches, d’expansion shell ou d’extensions VS Code.
- Pour hériter du shell de développement, omettre `env`. En mode Run, les valeurs ajoutées complètent l’environnement du projet. En mode Debug avec GDB, un objet `env` non vide remplace l’environnement du programme. Inclure alors les variables nécessaires, par exemple `"PATH": "${env:PATH}"`. Cette limite vaut aussi pour les variables définies par CTest lors du débogage direct.
- N’exécuter que les configurations de projets de confiance. Lire aussi la tâche de compilation. Laisser les secrets dans l’environnement local hérité, hors du dépôt, des arguments et du magasin Nix. Les exemples n’ont besoin d’aucun secret.
- `Alt+4` affiche la sortie du dernier lancement et son code de fin. Un échec de compilation bloque l’exécution. `Espace rq` arrête le travail. Si la compilation est interrompue, le programme ou le débogueur ne démarre pas, même si la tâche renvoie un succès. `Espace rR` relance le travail. Un seul Run actif à la fois. `Alt+5` affiche les panneaux de débogage. `F5` garde le démarrage classique et la reprise, `Espace dq` arrête la session, `Espace dR` la relance.

## Tester le projet

Si la commande de test manque, le panneau conserve son résultat précédent. Vérifier le `PATH` depuis `:terminal` et ouvrir Neovim dans le shell du projet. `:Settings!` permet de consulter les dimensions des panneaux. La hauteur de Run vaut dès son ouverture, y compris pendant une tâche de construction.

Ouvrir Neovim dans l’environnement du projet et enregistrer les sources. `Espace tn` vise le test proche, `tf` le fichier, `ta` la suite et `tD` le débogage, toujours après Espace. `Espace tr` bascule la sortie et le code de fin. `Entrée` suit une localisation, `]e` passe à la suivante. Si la sortie ne donne aucun emplacement exploitable, lire le message du test.

- **Rust**. `cargo test` utilise le paquet courant. Pour un fichier ou un test, Tree-sitter repère les fonctions annotées et leurs modules. Le filtre exact vise les chemins usuels sous `src/` et les cibles `tests/nom.rs`. Pour le débogage, Cargo construit les exécutables de test et propose un choix si nécessaire. Un avertissement signale un filtre exact qui ne lance aucun test malgré le code de sortie zéro de Cargo. Pour des macros génératrices de tests, un agencement atypique ou un workspace entier, vérifier le nombre de tests exécutés et utiliser au besoin la commande du projet, par exemple `cargo test --workspace`.
- **Python**. L’interpréteur actif lance `-m pytest`. pytest est fourni dans le `shell.nix` de l’exemple, sans dépendance système. Les tests proches suivent les noms usuels `test_…` et les méthodes de classe. Les paramétrisations d’une même fonction sont lancées ensemble. Pour un projet utilisant un autre outil, conserver sa commande dans le terminal ou dans Run.
- **C et C++**. Compiler avant le test. CTest recense en arrière-plan les cas déclarés dans `build` ou dans `CMAKE_BUILD_DIR`. Changer de fichier ou de fenêtre pendant cette étape annule la demande. Le fichier est relié à la cible via `compile_commands.json`. En présence de plusieurs cas du même exécutable ou d’une cible inconnue, choisir le cas dans la liste. Le mode fichier exécute les cas de la cible identifiée. CTest ne décrit pas forcément les lignes des tests ni les macros internes. À défaut d’emplacement dans la sortie, le saut peut donc viser `add_test`. Le débogage direct de l’exécutable reprend arguments, dossier et environnement simple, sans reproduire les fixtures CTest complexes.

### Choix d’intégration

Neo-tree, Trouble et Aerial proviennent du canal Nixpkgs épinglé. Leurs panneaux sont configurés à la demande. Les buffers, les terminaux, les diffs et quickfix sont natifs. Cette approche garde les pages Vim et réutilise le même contrôle avant application des modifications pour le LSP et ripgrep. Elle évite un second mécanisme d’écriture sur disque avec grug-far, un aperçu limité à la saisie avec inc-rename et les transformations syntaxiques supplémentaires de refactoring.nvim. Le sélecteur de tests utilise les outils du projet directement. L’adaptateur Rust de Neotest examiné dépend de cargo-nextest. Il n’y a ni découverte permanente, ni index global de type JetBrains, ni téléchargement de plugins au démarrage.

## Git

`Alt+9` ou `Espace gg` ouvre Lazygit à la racine du dépôt. Le panneau Files affiche le diff avant indexation. `Espace` traite le fichier entier. Pour choisir un bloc, ouvrir le diff avec `Entrée`, puis appuyer sur `Espace`. Pour isoler une seule ligne, taper `a` dans le diff avant `Espace`. Revenir avec `Échap` et examiner l’index avant `c`. Utiliser les panneaux Branches, Commits et Stash pour parcourir l’historique, changer de branche et gérer les mises de côté. `p` récupère les modifications et `P` publie. En cas de conflit, `Entrée` ouvre les deux versions. `Espace` choisit le bloc en surbrillance, `b` conserve les deux. Vérifier le résultat avant de poursuivre la fusion dans le menu `m`. `?` décrit les touches du contexte courant.

Avec `q` ou en masquant le panneau, Neovim actualise les fichiers propres, gitsigns et l’arbre. Les modifications non enregistrées restent en mémoire et ne sont pas incluses dans un commit. Avant de changer de branche, les enregistrer ou les mettre à l’abri. En cas de divergence, comparer avec le disque avant d’écrire. Les opérations distantes dépendent de l’authentification Git du compte.

Un nouveau dépôt démarre sur `main`. Git ouvre `nvim` pour `git commit`. Saisir le message puis `:wq`. En cas de conflit, `git mergetool` lance `nvimdiff`. Vérifier le résultat dans le buffer de fusion, enregistrer puis contrôler `git diff --cached` et `git status`. Les sauvegardes éventuelles restent soumises aux réglages de Git. Pour connaître l’origine d’une valeur, utiliser par exemple `git config --show-origin --get core.editor`.

L’identité Git reste à définir dans sa configuration personnelle ou celle du dépôt. Les valeurs locales, les variables d’environnement et les paramètres de projet gardent leur priorité.

## Codex dans Neovim

`:Codex` ouvre le CLI dans une séparation verticale. À la première utilisation, suivre son authentification habituelle. Les identifiants restent gérés par le CLI. Aucune connexion au lancement de Neovim. Quitter avec `/quit` dans une session connectée. Une deuxième invocation dans le même onglet et dépôt retrouve le terminal existant, sans y injecter une nouvelle demande. À la sortie normale, le panneau se ferme. En cas d’échec, lire le message puis fermer le terminal terminé.

| Commande | Touches | Contexte |
|---|---|---|
| `:Codex` | `Espace ac` | Conversation dans le projet. Avec une sélection, demande sa revue |
| `:CodexExplain` | `Espace ae` | Comprendre le code |
| `:CodexFix` | `Espace af` | Proposer une correction |
| `:CodexDoc` | `Espace ad` | Proposer une docstring ou un commentaire de documentation |
| `:CodexReview` | `Espace ar` | Examiner erreurs, risques et tests manquants |

Les quatre demandes ciblent le fichier enregistré. Pour cibler un passage, sélectionner avec `V` puis employer le raccourci, ou saisir par exemple `:12,24CodexExplain`. La plage couvre les lignes entières, même pour une sélection partielle. Le point de départ est la racine Git, à défaut le projet le plus proche identifié par Cargo, Python, CMake ou Make, puis le dossier du fichier ou le répertoire courant.

Le lanceur transmet le chemin et la plage au CLI, qui lit les fichiers sur disque. Un buffer modifié, illisible ou différent du disque bloque la demande contextualisée. Comparer les versions avant de relancer. La vérification a lieu au lancement, sans figer les fichiers pendant la conversation. La sélection oriente le modèle et ne limite pas son accès au seul texte sélectionné. Ne transmettre que des projets dont le partage est autorisé.

Le CLI démarre avec `--sandbox read-only`. Les approbations du CLI restent en vigueur. L’accès en lecture peut exposer du contenu confidentiel au service. Examiner le périmètre du dépôt avant de poser une question et garder les secrets hors du projet.

Pour reprendre du code proposé par `:CodexFix` sans exécuter de commande générée, procéder par bloc.

- Dans le terminal Codex, revenir au mode normal avec `Ctrl+\` puis `Ctrl+n`. Sélectionner uniquement les lignes de code avec `V` et les copier avec `"ay`. Vérifier les retours à la ligne et retirer les délimiteurs Markdown.
- Dans la source enregistrée, sélectionner les lignes à remplacer avec `V` puis taper `:CodexPreview a`. La sélection ajoute automatiquement la plage. La commande accepte un registre explicite de `a` à `z`, `0` ou `+`. Un registre nommé évite le presse-papiers partagé.
- Vérifier le diff. `q` annule et `Entrée` applique le texte littéral en mémoire. Si le fichier change entre-temps, recommencer. Relire, enregistrer avec `:w`, vérifier `git diff` et lancer les tests. Cette opération concerne une plage dans un fichier. Elle ne synchronise pas une conversation avec le contenu du buffer.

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

Nix installe les plugins et leurs dépendances. blink.cmp utilise son moteur Lua sans téléchargement de binaire. Les parseurs Tree-sitter sont livrés avec l’éditeur. `nvim-lspconfig` fournit les définitions des serveurs, et Neovim 0.12 utilise `vim.lsp.config` et `vim.lsp.enable`. Tree-sitter colore C, C++, Rust, Python, Nix, Lua, Bash, JSON, YAML et TOML. Gitsigns indique les changements Git. fzf-lua est le seul sélecteur. nvim-dap pilote les adaptateurs et dap-ui gère leurs panneaux, avec nvim-nio comme dépendance.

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

## Choisir un projet et son éditeur

`Super+p` parcourt à la demande `~/projects` et `~/42` s’ils existent. La recherche descend au plus trois niveaux et examine au plus 400 dossiers, 512 entrées par dossier et 100 sous-dossiers par niveau de chaque branche. Elle s’arrête aux marqueurs de projet, ignore les liens, dossiers cachés et sorties courantes de compilation. Pour un monorepo, utiliser `F3` sur le sous-projet. Les 20 derniers chemins restent locaux. **Forget** efface le choix mémorisé et les entrées manuelles ou récentes. Un projet redécouvert sous une racine peut réapparaître.

Priorité à `F4` pour cette ouverture, puis à l’exception de dossier, à la règle de langage et enfin à **Framework Config → Editors → Open projects with**. Pour un projet mixte, inconnu ou un IDE absent, le sélecteur propose les choix disponibles. Lister les fichiers ne lance ni installation ni compilation. Ouvrir un projet approuvé peut démarrer ses outils de langage.

Neovim reçoit la racine dans une session Kitty/Zellij dérivée du chemin complet. Deux projets homonymes gardent des sessions distinctes. Réattacher une session conserve son environnement initial. Un projet JetBrains est transmis directement au lanceur installé. Une instance déjà ouverte peut conserver l’ancien environnement. Vérifier les SDK du projet dans l’IDE.

### Environnement de projet

Lire `.envrc`, `shell.nix` et leurs imports avant d’autoriser du code. Pour un projet de confiance avec `shell.nix`, le contenu minimal de `.envrc` est `use nix`. Après examen seulement, `direnv allow .` autorise le contenu courant. `direnv deny .` révoque cette autorisation. Une modification de `.envrc` demande un nouvel accord. Examiner aussi toute évolution des scripts importés.

Bash charge l’environnement à l’entrée et le retire à la sortie. Depuis le sélecteur, un `.envrc` placé à la racine est demandé à direnv seulement au lancement. En cas de refus, ouvrir sans direnv ou annuler. Comparer `command -v go` et `go env GOROOT` au résultat de `:echo exepath('go')` et `:!go env GOROOT`. Vérifier aussi `:!node --version`. Relancer le processus concerné après avoir enregistré son travail si un ancien serveur ou IDE garde un PATH obsolète. [nix-direnv](https://github.com/nix-community/nix-direnv#usage-example)

### JetBrains et IdeaVim

| Projet | Paquet et lanceur | Vérification locale |
|---|---|---|
| C, C++ | `clion`, désactivé sur cette révision | Vérifier les avertissements Nixpkgs avant de l’activer. Utiliser Neovim avec clangd en attendant. |
| Python | `pycharm` | Choisir le Python du projet, en général `.venv/bin/python`. |
| Rust | `rust-rover` | Sélectionner la chaîne du shell et contrôler `cargo --version` et les sources standard. |
| Go | `goland` | **Settings → Go → GOROOT**, comparer à `go env GOROOT`. Choisir le SDK local si besoin. |
| JS, TS, TSX, SolidJS | `webstorm` | Sélectionner le Node du projet, le gestionnaire déclaré et `node_modules/typescript`. Conserver le `tsconfig.json` de Solid. |

L’installation inclut IdeaVim 2.49.1 via l’archive vérifiée dans [editors.nix](../modules/editors.nix). Les produits restent gérés par Nix, sans Toolbox. Lancer chaque IDE retenu, examiner **Settings → Plugins → Installed → IdeaVim** et activer le mode Vim si nécessaire. Le lanceur prépare une fois le thème clair et les polices sur les profils compatibles, avec [sauvegarde, réapplication et exceptions](desktop.md#jetbrains). Conserver EditorConfig et les règles du projet. Les comptes, licences, SDK et raccourcis restent privés.

Vérifier [les conditions JetBrains](https://sales.jetbrains.com/hc/en-gb/articles/18950890312210-The-free-non-commercial-licensing-FAQ) et [l’offre étudiante](https://www.jetbrains.com/community/education/). CLion, RustRover et WebStorm proposent une licence non commerciale sous conditions. Prévoir un droit distinct pour GoLand, notamment une licence éducative si éligible. PyCharm distingue le cœur gratuit et les fonctionnalités Pro. Un paquet installé ne vaut pas activation.

Le lien `~/.ideavimrc` est créé à la connexion seulement si le chemin est libre. En présence d’un fichier personnel, examiner `/etc/framework/ideavimrc` et intégrer les lignes souhaitées. Dans **Framework Config**, `F3 → IdeaVim mappings` montre le brouillon. Comparer à `:nmap gd` et `:actionlist RenameElement` dans l’IDE. Le plugin suit les raccourcis Neovim partagés en mode normal. Ne pas importer le Lua.

| Touches par défaut | Action dans l’IDE |
|---|---|
| `gd`, `K`, `Alt+F7` | Déclaration, documentation, usages |
| `Espace rn` ou `Maj+F6`, `Espace ca`, `Espace fm` | Renommer, intentions, reformater |
| `Espace ff`, `Espace fg`, `Espace fa` | Fichier, texte du projet, action |
| `F2`, `Maj+F2` | Erreur suivante ou précédente |
| `Espace tn`, `Espace tD` | Exécuter ou déboguer le contexte reconnu par l’IDE, qui peut être une classe entière |
| `Maj+F10`, `Maj+F9` | Lancer ou déboguer la configuration choisie |
| `Alt+1/6/7/9` | Panneaux du keymap JetBrains lorsqu’ils existent |

Tester une sélection suivie de `y`, puis coller dans Kitty. En cas d’interception, contrôler **Settings → Editor → Vim**. Le [gestionnaire de conflits](https://github.com/JetBrains/ideavim/wiki/sethandler) permet de rendre une touche à l’IDE en insertion tout en la gardant pour Vim en mode normal. Les usages, le diff de renommage et le contexte d’exécution suivent les capacités de chaque IDE.

### Go et SolidJS

Depuis la racine du dépôt, essayer chaque exemple dans son propre terminal.

```bash
cd examples/go
go test ./...
go vet ./...
go run .
nvim main_test.go
```

Dans `TestGreeting`, essayer `:TestNearest`, `:TestFile` et `:TestSuite`. Le filtre vise les fonctions de test nommées du fichier. Les sous-tests dynamiques restent gérés par Go. `:TestDebug` utilise Delve en mode test. `:RunProject` propose le paquet courant, `:DebugProject` le lance via Delve. Un `launch.json` peut employer `type` égal à `go` avec `mode` égal à `debug` ou `exec`.

```bash
cd examples/solid
npm ci
npm run check
npm run build
npm run dev
```

`npm ci` installe les versions du verrou dans cet exemple et remplace son éventuel dossier `node_modules`. Utiliser une copie de travail dédiée. Ouvrir l’URL locale annoncée, puis arrêter Vite avec `Ctrl+c`. Dans `src/index.tsx`, contrôler `:checkhealth vim.lsp` et lancer `:RunProject` pour choisir un script. Le sélecteur vérifie `packageManager` et les verrous npm, pnpm, Yarn ou Bun. Les outils alternatifs relèvent du shell du projet. Aucune installation à l’ouverture. `Espace fm` préfère le Prettier local dans les types web pris en charge. La recherche de scripts, de verrous et de Prettier s’arrête à la racine du dépôt Git. Ne lancer ces outils que dans un projet de confiance. ESLint passe par le script de lint déclaré. Aucun préréglage React forcé. [Documentation Solid](https://docs.solidjs.com/)
