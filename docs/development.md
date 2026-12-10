# Développer sur le poste

## C et C++ à 42

GCC fournit `cc`, `gcc`, `c++` et `g++`. Clang est aussi disponible avec `clang` et `clang++`. Sa priorité inférieure dans le profil évite l'ambiguïté sur `cc`. GDB, Make, CMake et pkg-config sont installés sur le système.

Depuis un petit projet contenant `main.c`, ces commandes compilent avec les avertissements usuels de 42, puis lancent le débogueur. `-g` ajoute les symboles de debug et `-o` nomme l'exécutable.

```bash
cc -Wall -Wextra -Werror -g main.c -o demo
gdb ./demo
```

Dans GDB, `start` s'arrête à l'entrée de `main`, `next` avance d'une ligne, `quit` sort. Dans un projet CMake, `cmake -S . -B build` configure le dossier de construction et `cmake --build build` compile. Un Makefile de 42 peut continuer d'utiliser `cc`. Tester également sur le Linux de l'école avant de rendre un projet sensible à la version de libc ou du compilateur.

Sur NixOS, les compilateurs fournis par Nixpkgs sont des wrappers. Ils savent où trouver leurs propres en-têtes et bibliothèques dans `/nix/store`. Une dépendance telle que zlib entre dans le `buildInputs` du projet. Coder en dur `/usr/include` ou `/usr/lib` rendrait le projet moins portable. Un ELF tiers peut annoncer « No such file or directory » alors que le fichier existe, parce que son interpréteur dynamique manque. Vérifier avec `file ./programme` et `readelf -l ./programme` (outils temporaires via `nix-shell -p file binutils`). Préférer recompiler ou utiliser le paquet Nixpkgs. Si l'école impose Debian pour un exercice, utiliser l'image du projet avec Docker.

## Rust

| Stratégie | Avantage | Coût |
|---|---|---|
| `rustc`, Cargo et composants dans Nixpkgs | Versions fixées avec le système, retour arrière en une génération | Un compilateur supplémentaire par projet demande une autre source Nixpkgs ou un autre mécanisme |
| Rustup fourni par Nixpkgs | Lit le `rust-toolchain.toml` du projet, sert plusieurs compilateurs et gère leurs composants | Premier téléchargement par compte, espace dans le home, versions indépendantes du rollback système |

Le dépôt installe **Rustup seul** et les wrappers de la distribution. Le paquet Nixpkgs adapte les binaires Rust téléchargés pour NixOS. Dans Konsole, en tant que `leona`, initialiser la chaîne de travail courante.

```bash
rustup default stable
rustup component add rustfmt clippy rust-analyzer rust-src
rustc --version
cargo --version
```

`default stable` établit le compilateur par défaut. `component add` ajoute le formatage, les diagnostics, le serveur de langage et les sources standard pour la navigation. `rustup update stable` actualise cette chaîne flottante. Nix met à jour le programme Rustup lors des reconstructions.

Pour un projet versionné, copier `examples/rust/rust-toolchain.toml` à sa racine. Il fixe **1.100.1** et les composants. Dans le projet, `rustup toolchain install` installe explicitement la chaîne déclarée. `rustup show active-toolchain` affiche celle effectivement choisie. Versionner `Cargo.lock` lorsque le projet exige des résolutions de dépendances identiques.

```bash
cargo new rust-check
cd rust-check
cargo run
cargo fmt --check
cargo clippy -- -D warnings
cargo test
```

`new` crée un binaire minimal. `run` compile et exécute. `fmt --check` vérifie le format. Clippy transmet `-D warnings` au compilateur pour traiter les avertissements en erreurs. `test` lance les tests du projet. Pour GDB, `cargo build` crée le binaire de debug puis `rust-gdb target/debug/rust-check` le charge.

## Python et dépendances natives

Depuis un projet, créer le venv au premier lancement.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip --version
```

`-m` exécute un module avec l'interpréteur choisi. `source` active les chemins du venv dans le shell courant. Si le projet fournit `requirements.txt`, `python -m pip install -r requirements.txt` installe ses dépendances et `deactivate` quitte le venv. Ignorer `.venv/` dans le Git du projet. Recréer le venv après un changement de version majeure ou mineure de son interpréteur.

Pour une extension compilée, entrer d'abord dans le `nix-shell` qui fournit la bibliothèque, puis créer ou activer le venv. Si une wheel précompilée attend des bibliothèques Linux à des chemins conventionnels, utiliser si possible le paquet Python de Nixpkgs ou construire depuis les sources dans ce shell. Éviter les variables de bibliothèques globales.

## Les trois exemples

Copier le `shell.nix` approprié à la racine du projet, lancer `nix-shell` dans ce dossier puis `exit` pour retrouver le shell ordinaire. Autre possibilité, `nix-shell /etc/nixos/nixos-config/examples/c/shell.nix` ouvre l'exemple depuis le répertoire courant. `mkShell` fournit déjà le compilateur du stdenv.

| Exemple | Apport local | Essai dans le shell |
|---|---|---|
| `examples/c` | zlib, Make, CMake, GDB, pkg-config | `pkg-config --cflags --libs zlib` indique comment compiler et lier |
| `examples/python` | Python et SQLite, y compris les fichiers de développement | `pkg-config --modversion sqlite3`, puis créer un venv |
| `examples/rust` | Rustup, GDB, pkg-config et OpenSSL | `pkg-config --modversion openssl`, puis `cargo build` dans le projet |

Les outils exécutés pendant la compilation vont dans `nativeBuildInputs`. Les bibliothèques auxquelles le programme est lié vont dans `buildInputs`. Un exercice autonome avec un seul `main.c` peut simplement utiliser le compilateur global. Pour reproduire le shell sur un autre ordinateur, utiliser le même canal ou `nix-shell -I nixpkgs=URL_ARCHIVE`, en remplaçant `URL_ARCHIVE` par l'URL de `nixpkgs-channel` suivie de `/nixexprs.tar.zst`. Les versions pip et Cargo appartiennent au projet.

## JetBrains et IdeaVim

| IDE | Configuration après le premier lancement |
|---|---|
| CLion | Sur la révision livrée, ouvrir **JetBrains Toolbox**, installer la dernière version stable corrigée de CLion (au minimum 2026.3.0.2 pour les deux alertes du paquet). Le lancer depuis Toolbox. Dans **Settings → Build, Execution, Deployment → Toolchains**, sélectionner les exécutables système de GCC/G++, CMake, Make et GDB. |
| PyCharm | **Add Interpreter → Existing environment**, choisir le fichier `.venv/bin/python` du projet. |
| IntelliJ IDEA | Le runtime embarqué sert à lancer l'IDE. Pour compiler du Java, ajouter un JDK correspondant au projet dans son shell (p. ex. `pkgs.jdk21`), puis choisir son chemin sous **Project Structure → SDKs**. |
| RustRover | Renseigner le répertoire `/run/current-system/sw/bin` pour la toolchain si l'autodétection échoue. Vérifier que la version affichée dans le projet correspond à `rustup show active-toolchain`. Utiliser le GDB système si le débogueur embarqué ne démarre pas. |

`command -v gcc g++ cmake make gdb` affiche les chemins à sélectionner. Pour un projet avec des bibliothèques natives, **fermer les instances de l'IDE concerné** puis lancer `pycharm .`, `intellij-idea .` ou `rust-rover .` depuis son `nix-shell`. Une instance déjà ouverte depuis le bureau peut réutiliser son ancien environnement. Pour CLion géré par Toolbox, quitter aussi Toolbox avant de le relancer avec `jetbrains-toolbox` depuis le shell. Vérifier la détection dans le journal CMake ou Cargo du projet.

Installer **IdeaVim** depuis **Settings → Plugins → Marketplace** dans les IDE souhaités. Les plugins restent dans le profil utilisateur. Les trois IDE empaquetés se mettent à jour avec Nixpkgs. Le module sélectionne automatiquement le paquet natif CLion quand ses métadonnées ne signalent plus de vulnérabilité connue. Après cette transition, vérifier la nouvelle installation avant de retirer la copie gérée par Toolbox. Le dépôt ne fixe pas la version de cette copie utilisateur. Les licences JetBrains applicables restent celles du produit et de l'usage.

## Docker

```bash
sudo docker version
sudo docker compose version
sudo docker run --rm hello-world
```

Les deux premières commandes vérifient client, démon et plugin Compose. La troisième télécharge l'image de démonstration et la lance. `--rm` retire le conteneur de test à la fin. Le socket Unix local démarre Docker à la demande. Pour un projet Compose, `sudo docker compose up -d` lance les services en arrière-plan. Les données persistantes résident dans les volumes ou les répertoires déclarés par le projet.

[Manuel Nixpkgs](https://nixos.org/manual/nixpkgs/stable/) · [Sélection des toolchains Rust](https://rust-lang.github.io/rustup/overrides.html) · [Mises à jour de CLion](https://www.jetbrains.com/help/clion/update.html)
