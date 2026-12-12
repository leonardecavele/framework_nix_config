# Vérification et dépannage

## Vérifier une génération avec un compte vierge simulé

Depuis la racine du dépôt, choisir l’une de ces commandes, sans sudo.

| Génération | Commande |
|---|---|
| Système démarré | `bash tests/fresh-install.sh` |
| Après `nixos-rebuild build`, avant activation | `bash tests/fresh-install.sh ./result` |

Le script lance Bash avec un environnement vide et un dossier personnel temporaire. Il charge les variables de la génération et limite le `PATH` à son profil système. Il copie les sources des exemples sans les caches, les binaires ni les venv du compte. Il utilise Cargo hors ligne, vérifie Compose sans démarrer le démon et supprime ses fichiers temporaires à la sortie. Un succès se termine par `Fresh profile checks passed`.

Le test vérifie les outils installés indépendamment des shells de projet. Pour contrôler aussi ces derniers, lancer `nix-shell --pure --run 'pkg-config --modversion zlib'` dans `examples/c`, avec `openssl` dans `examples/rust` et `sqlite3` dans `examples/python`. Les paquets propres à ces environnements peuvent être téléchargés à la première ouverture.

## Résultats obtenus sur la configuration du dépôt

| Essai exécuté | Résultat et portée |
|---|---|
| Évaluation NixOS 26.11, révision `c8885d2a398f53541d10ffc942829889bb43c941` | Le système s'évalue avec et sans l'image locale, sur matériel de test x86-64 à racine tmpfs. Avec image, le service de fond d'écran est généré. Sans image, Sway conserve la couleur de secours. |
| Construction système | Le noyau, l’initrd, le profil logiciel, les unités et le manuel ont été construits. Le banc refuse les sockets Unix nécessaires au générateur parallèle du manuel. Le test a utilisé le même générateur en mode séquentiel, uniquement dans la configuration de test. La construction standard reste à valider dans la VM. |
| Options système | Sway actif, Plasma et SDDM désactivés, TTY en US, huit générations GRUB, groupes supplémentaires de `leona` limités à `wheel` et `networkmanager`. Backend de portail GTK par défaut et wlr pour la capture. |
| Terminal | Zellij 0.46.0 reconnaît le fichier KDL du dépôt avec `setup --check`. Le profil Nix fournit Kitty, Firefox, l'extension Vimium signée, jq, les utilitaires Wayland et les outils de développement. |
| C et C++ | Deux exécutables CMake Debug construits et exécutés, résultat `42`. Neovim a obtenu de clangd une définition, un renommage dans trois fichiers par langage, des suggestions de complétion, des diagnostics après insertion d'une faute et des éditions de formatage. |
| Rust | Le profil neuf fournit Rust 1.99.1 et rust-analyzer sans installation utilisateur. `cargo run --frozen` affiche `42`. Formatage, Clippy, compilation des tests, définition, renommage, complétion, diagnostic et navigation de `println!` vers les sources standard du store validés. |
| Python | Exécution avec le Python système et dans une venv. BasedPyright et Ruff valident les exemples. Les tests couvrent définition, renommage, complétion, diagnostics, formatage et correction d’un import inutilisé. Vérification du choix de l’interpréteur système, d’une `.venv` locale et d’une venv active. |
| Neovim | Chargement des plugins, présence de la commande `:FzfLua`, des dix parseurs et de leurs règles de coloration. Les serveurs Bash, Lua et Nix ont formaté des fichiers réels. L’interface de sélection fzf-lua nécessite un socket local et reste à tester dans la VM. |
| Débogage | debugpy a arrêté le programme Python sur `value == 42` avec et sans venv. Inspection de `value`, ouverture et fermeture des panneaux, reprise et fin validées. GDB et rust-gdb répondent au protocole DAP et trouvent les points d’arrêt C, C++ et Rust. Le banc interdit `ptrace`, donc l’arrêt en exécution et l’inspection des programmes natifs restent à vérifier dans la VM. |
| Environnements des projets | Les trois shells purs fournissent leurs bibliothèques et permettent les compilations ou l’exécution. Les tests Neovim passent aussi dans les trois shells ordinaires. |
| Session graphique | Le banc ne permet pas à wlroots d'ouvrir son socket Wayland. Aucune connexion TTY, session Sway ou fenêtre Kitty/Firefox n'a été validée visuellement ici. L'installation VirtualBox et ses générations sont restées sur ta machine. |

## Rejouer les tests de l'éditeur

Pour isoler un test, ouvrir le dossier correspondant. En C et C++, générer d’abord `build/compile_commands.json` avec les commandes CMake du [guide de développement](development.md). Rust et Python sont prêts dès la connexion. Les modifications du test LSP restent dans le buffer et sont abandonnées à la sortie.

| Répertoire courant | Commande |
|---|---|
| `examples/c` | `nvim --headless main.c '+luafile ../../tests/lsp.lua'` |
| `examples/c` | `nvim --headless main.cpp '+luafile ../../tests/lsp.lua'` |
| `examples/rust` | `nvim --headless src/main.rs '+luafile ../../tests/lsp.lua'` |
| `examples/python` | `nvim --headless main.py '+luafile ../../tests/lsp.lua'` |
| `examples/python` | `nvim --headless main.py '+luafile ../../tests/python-debug.lua'` |

`--headless` exécute le vrai Neovim sans terminal interactif. `+luafile` lance les contrôles. Un succès affiche le nom du serveur et les résultats. En cas d'échec, la commande sort avec le code 1. Pour vérifier visuellement la liste des références et le sélecteur fzf-lua, suivre le premier exercice du guide puis chercher `doubled` avec `Espace fg`. Pour GDB, reprendre le tableau du guide dans chaque langage et contrôler `Scopes`, `Watches` et la ligne courante.

## Première session dans VirtualBox

| Essai | Manipulation et critère |
|---|---|
| Avant de redémarrer | Depuis le clone dans le home, exécuter `sudo nixos-rebuild build -I nixos-config="$PWD/configuration.nix"`. Attendre le succès, puis utiliser `boot` et redémarrer selon le README. Garder la génération KDE. |
| Connexion et secours | TTY1 demande le mot de passe de `leona`. Après connexion, Kitty + Zellij prennent le bureau. Vérifier `Super+Shift+e` puis `Entrée` : retour à TTY1. Taper `sway` pour repartir. TTY2, un shell ouvert dans Kitty et une session SSH éventuelle ne doivent pas lancer Sway. |
| Tiling et apparence | `Super+b` ouvre Firefox à gauche du terminal initial. Fermer Firefox avec `Super+Shift+q` : Kitty reprend toute la surface. Ouvrir Wofi, Mako et une deuxième fenêtre. Vérifier la lisibilité du focus, des menus et du texte sur l'image dans Kitty, Zellij et Neovim. |
| Clipboard et captures | `printf 'devbook' \| wl-copy` puis `wl-paste` doit rendre `devbook`. Dans Neovim, copier une ligne avec `yy` et la coller dans Firefox. Vérifier aussi le sens inverse. `Shift+Impr. écran` puis `wl-paste --list-types` doit proposer `image/png`. `Super+Impr. écran` doit créer un PNG dans `~/Pictures/Screenshots`. |
| Notifications et polkit | `notify-send Devbook Test` envoie une notification temporaire à Mako. Depuis un terminal de la session, `pkexec id` doit ouvrir la demande d'authentification puis afficher l'identité root après validation. |
| Firefox | Dans `about:support`, vérifier « Window Protocol » Wayland, puis `about:policies` et `about:addons` pour Vimium. Essayer un téléchargement, l'ouverture d'un PDF et le sélecteur de fichiers. Tester la lecture Navidrome, le micro et le partage d'un écran sur Discord Web en autorisant uniquement les périphériques voulus. |
| Audio et énergie | `wpctl status` liste sorties et entrées. Essayer volume, silence et casque. `Super+Échap` doit verrouiller. Après sauvegarde du travail, essayer `systemctl suspend` : le réveil doit demander le mot de passe. Le verrouillage automatique est prévu après dix minutes d'inactivité. |
| Docker et récupération | Tester `sudo docker version`, `sudo docker compose version` et `sudo lazydocker`. Vérifier ensuite une fois l'accès à la génération KDE dans GRUB avant de valider la migration. |

## Si une étape coince

- **Écran noir après le mot de passe.** Aller sur TTY2 et lire `journalctl -b -p warning`. Si Sway a quitté, essayer depuis TTY1 `sway -d > ~/sway.log 2>&1`, qui conserve ses diagnostics. Après sa sortie, lire `vim ~/sway.log`. Vérifier le contrôleur VirtualBox VMSVGA et l'accélération 3D VM arrêtée. À titre d'essai ponctuel sur la VM, `WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1 sway` teste le rendu logiciel. Si Kitty seule échoue, essayer dans un shell de la session Wayland `LIBGL_ALWAYS_SOFTWARE=1 kitty`. Ne conserver les réglages d'invité que sur la VM.
- **Résolution ou presse-papiers hôte/invité.** `swaymsg -t get_outputs` liste sorties et modes réels. Tester le redimensionnement de la fenêtre VirtualBox et le réglage de presse-papiers bidirectionnel. Comparer au test intra-invité `wl-copy` / `wl-paste`. Le partage VirtualBox dépend de sa version, de la session et des Guest Additions. Conserver la configuration d'invité déjà validée dans la VM. Si elle en a besoin, évaluer localement `virtualisation.virtualbox.guest.enable = true;`. Tester le changement dans une nouvelle génération.
- **Fond uni alors que l'image est présente.** Vérifier sa somme et son emplacement au moment du build, puis `systemctl --user status wallpaper.service`. `journalctl --user -b -u wallpaper.service` isole son journal. Sans image au build, l'absence de cette unité est normale.
- **Partage d'écran ou sélecteur absent.** `echo "$XDG_CURRENT_DESKTOP"` doit inclure `sway`. Dans la session, `systemctl --user status pipewire wireplumber xdg-desktop-portal xdg-desktop-portal-wlr xdg-desktop-portal-gtk` contrôle les services après une demande de partage ou de fichier. Vérifier qu'une configuration personnelle Sway inclut `/etc/sway/config.d/nixos.conf`.
- **Configuration différente du dépôt.** `ls -l ~/.config/kitty/kitty.conf` distingue le fichier personnel du lien déclaratif. `fc-match "Cascadia Mono"` identifie la police choisie. Pour les sites qui imposent leur propre apparence, vérifier aussi leur réglage de thème.
- **Sur le Framework.** Tester capot, seconde sortie vidéo et touches Fn sur le matériel. `brightnessctl -l` liste les contrôleurs exposés, `powerprofilesctl list` les profils disponibles, `nmcli device wifi list` les réseaux visibles. Dans une VM en NAT, l'invité voit en général un adaptateur Ethernet virtuel. Pour du matériel Bluetooth présent, ajouter localement `hardware.bluetooth.enable = true;`, reconstruire et utiliser `bluetoothctl` pour l'appairage. Tester le casque dans `wpctl status`. Les données de batterie et la luminosité dépendent également du matériel présenté.

Le retour depuis GRUB et la restauration du profil de démarrage sont détaillés dans le [README](../README.md). Les essais de disque partagé, de dual boot et de sauvegarde sont réservés au [guide du Framework](migration.md).
