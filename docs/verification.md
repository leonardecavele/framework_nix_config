# Vérification et dépannage

## Vérifier une génération avec un compte vierge simulé

Depuis la racine du dépôt, choisir l’une de ces commandes, sans sudo.

| Génération | Commande |
|---|---|
| Système démarré | `bash tests/fresh-install.sh` |
| Après `nixos-rebuild build`, avant activation | `bash tests/fresh-install.sh ./result` |

Le script lance Bash avec un environnement vide et un dossier personnel temporaire. Il charge les variables de la génération et limite le `PATH` à son profil système. Il copie les sources des exemples sans les caches, les binaires ni les venv du compte. Il utilise Cargo hors ligne, vérifie Compose sans démarrer le démon et supprime ses fichiers temporaires à la sortie. Un succès se termine par `Fresh profile checks passed`.

Le test vérifie les outils installés indépendamment des shells de projet. Il contrôle aussi le lien de `wallpaper.service` dans la cible Sway, le chemin du fond dans les deux configurations et les déclencheurs du verrouillage. Il ne verrouille pas la session. Chaque invocation de Neovim est limitée à 240 secondes. Le test vérifie les emplacements des points d’arrêt natifs sans exécuter ces programmes sous GDB. Les arrêts réels se testent séparément ci-dessous.

Le même script teste les valeurs Git de la génération, les états de l’invite Bash (succès, erreur, branche, révision détachée, hors dépôt) et deux shells d’une même session simulée. Il vérifie le thème et les options de Neovim, les bascules de diagnostic et de complétion, la restauration du curseur, la priorité d’EditorConfig, les aperçus de définition et la détection Python. Les tests de découverte interceptent les entrées de fzf-lua. Ceux de Codex interceptent les arguments de lancement, sans compte ni réseau, et vérifient le refus des modifications non enregistrées et des changements externes.

Pour contrôler les bibliothèques des shells de projet, lancer `nix-shell --pure --run 'pkg-config --modversion zlib'` dans `examples/c`, avec `openssl` dans `examples/rust` et `sqlite3` dans `examples/python`. Les paquets propres à ces environnements peuvent être téléchargés à la première ouverture.

## Résultats obtenus sur la configuration du dépôt

L’[audit technique](audit.md) distingue les contrôles de la révision actuelle, les mesures comparatives et les limites du banc. Les essais à deux écrans et le changement de résolution ci-dessous proviennent de la mise en place initiale du fond.

| Essai exécuté | Résultat et portée |
|---|---|
| Évaluation NixOS 26.11, révision `c8885d2a398f53541d10ffc942829889bb43c941` | Évaluation sur matériel de test x86-64 à racine tmpfs, sans fichier image local. Nix a récupéré et vérifié le JPEG à la construction. |
| Construction système | Le noyau, l’initrd, le profil logiciel, les unités et le manuel ont été construits. Le banc refuse les sockets Unix nécessaires au générateur parallèle du manuel. Le test a utilisé le même générateur en mode séquentiel, uniquement dans la configuration de test. La dérivation standard a ensuite été construite dans une VM QEMU hors ligne avec le parallélisme du manuel inchangé. Le second appel a retrouvé le même chemin. |
| Options système | Sway actif, Plasma et SDDM désactivés, TTY en US, huit générations GRUB, groupes supplémentaires de `leona` limités à `wheel` et `networkmanager`. Backend de portail GTK par défaut et wlr pour la capture. |
| Terminal | Zellij 0.46.0 reconnaît le KDL de la génération avec `setup --check`. Dans une session vierge, le shell a reçu la saisie et les divisions `s` et `v` ont fonctionné avec le préfixe habituel. Le profil Nix fournit Kitty, Firefox, l'extension Vimium signée, jq, les utilitaires Wayland et les outils de développement. |
| C et C++ | Deux exécutables CMake Debug construits et exécutés, résultat `42`. Neovim a obtenu de clangd une définition, un renommage dans trois fichiers par langage, des suggestions de complétion, des diagnostics après insertion d'une faute et des éditions de formatage. |
| Rust | Le profil neuf fournit Rust 1.99.1 et rust-analyzer sans installation utilisateur. `cargo run --frozen` affiche `42`. Formatage, Clippy, compilation des tests, définition, renommage, complétion, diagnostic et navigation de `println!` vers les sources standard du store validés. |
| Python | Exécution avec le Python système et dans une venv. BasedPyright et Ruff valident les exemples. Les tests couvrent définition, renommage, complétion, diagnostics, formatage et correction d’un import inutilisé. Vérification du choix de l’interpréteur système, d’une `.venv` locale et d’une venv active. |
| Neovim | Chargement des plugins, présence de la commande `:FzfLua`, des dix parseurs et de leurs règles de coloration. Les serveurs Bash, Lua et Nix ont formaté des fichiers réels. Dans la VM, fzf-lua a listé les fichiers source puis rendu la fenêtre initiale. Les raccourcis de complétion sont testés après l’événement `InsertEnter`. |
| Débogage | debugpy a arrêté le programme Python sur `value == 42` avec et sans venv. Inspection de `value`, ouverture et fermeture des panneaux, reprise et fin validées. GDB et rust-gdb répondent au protocole DAP et trouvent les points d’arrêt C, C++ et Rust. Les trois programmes natifs ont aussi atteint leur point d’arrêt conditionnel dans la VM QEMU. La valeur, la ligne, le fichier, les panneaux et la reprise ont été contrôlés. |
| Environnements des projets | Les trois shells purs fournissent leurs bibliothèques et permettent les compilations ou l’exécution. Les tests Neovim passent aussi dans les trois shells ordinaires. |
| Session graphique | VM NixOS sous QEMU hors ligne, Sway en mode headless avec rendu Pixman. Kitty, Zellij, Soteria et Firefox démarrent. Un profil Firefox vierge active Vimium 2.4.2 hors ligne. La connexion TTY réelle, les portails et les périphériques restent à vérifier sur la cible. |
| Fond Mars Express | Démarrage automatique sur deux sorties, passage de 1280 × 720 à 1440 × 960, reprise après arrêt forcé du démon. Les captures avant et après redémarrage du service sont identiques. |
| Verrouillage | Dans la VM, image immobile pendant la saisie et après un mot de passe erroné. Le redémarrage du surveillant conserve le verrou en cours. Session encore ouverte à 590 s, premier relevé verrouillé à 601 s pour le délai de 600 s. Le test du noyau (`pm_test=freezer`) a confirmé la présence du verrou avant le gel et au retour. |

## Rejouer les tests de l'éditeur

Pour isoler un test, ouvrir le dossier correspondant. En C et C++, générer d’abord `build/compile_commands.json` avec les commandes CMake du [guide de développement](development.md). Rust et Python sont prêts dès la connexion. Les modifications du test LSP restent dans le buffer et sont abandonnées à la sortie.

| Répertoire courant | Commande |
|---|---|
| `examples/c` | `nvim --headless main.c '+luafile ../../tests/lsp.lua' +cquit` |
| `examples/c` | `nvim --headless main.cpp '+luafile ../../tests/lsp.lua' +cquit` |
| `examples/rust` | `nvim --headless src/main.rs '+luafile ../../tests/lsp.lua' +cquit` |
| `examples/python` | `nvim --headless main.py '+luafile ../../tests/lsp.lua' +cquit` |

Pour les sessions DAP natives, compiler d’abord en mode Debug selon le guide (`cargo build --frozen` en Rust). Ces essais nécessitent un environnement qui autorise le débogage de ses propres processus. Garder les restrictions de la machine si elle refuse le traçage.

| Répertoire courant | Commande |
|---|---|
| `examples/c` | `nvim --headless main.c '+luafile ../../tests/debug.lua' +cquit` |
| `examples/c` | `nvim --headless main.cpp '+luafile ../../tests/debug.lua' +cquit` |
| `examples/rust` | `nvim --headless src/main.rs '+luafile ../../tests/debug.lua' +cquit` |
| `examples/python` | `nvim --headless main.py '+luafile ../../tests/debug.lua' +cquit` |

`--headless` exécute le vrai Neovim sans terminal interactif. `+luafile` lance les contrôles. Chaque script quitte Neovim après le test. Si Lua ne se charge pas, `+cquit` force une sortie en erreur. Pour vérifier visuellement la liste des références et le sélecteur fzf-lua, suivre le premier exercice du guide puis chercher `doubled` avec `Espace fg`. Pour GDB, reprendre le tableau du guide dans chaque langage et contrôler `Scopes`, `Watches` et la ligne courante.

## Contrôles dans la session graphique

Utiliser des données de test sans secret. Conserver un shell hors Zellij avec `kitty bash` pour isoler un éventuel conflit de raccourcis.

- **Démarrage.** Vérifier que le premier shell de `dev` affiche Macchina. Diviser le panneau avec `Ctrl+Espace` puis `v` et vérifier que le second ne montre que l’invite. Comparer le résultat de `macchina` et la détection matérielle sur le Framework. Si une ancienne configuration personnelle masque le thème, examiner `ls -l ~/.config/macchina ~/.config/macchina/themes`. Les liens de connexion ne remplacent aucun fichier existant.
- **Navigation.** Ouvrir un exemple dans le panneau gauche puis lancer `:vsplit`. Depuis la fenêtre gauche, deux `Ctrl+l` doivent traverser la séparation Vim puis celle de Zellij. Revenir avec le préfixe puis `h`. Vérifier que `Ctrl+l` reste local à Bash et que le préfixe fonctionne dans les fenêtres de débogage, fzf et Codex. Détacher puis reprendre `dev` depuis le shell séparé.
- **Éditeur.** Chercher `rename` avec `Espace ?` après connexion du serveur. Chercher `DiagnosticToggle` avec `Espace fa`. Sur une erreur, masquer les messages, vérifier la marge, les sauts et `Ctrl+p`. Couper les suggestions avec `Espace tc`, vérifier `Alt+/` en insertion, puis réactiver les deux options. Tester `Shift+F6` et annuler avec `Échap`.
- **Presse-papiers.** Dans un fichier de test, copier avec `yy`, puis avec `v`, un déplacement et `y`. Coller dans Firefox avec `Ctrl+v`. Copier un autre texte dans Firefox et faire `p` dans Neovim. Comparer `"+yy`, `"ayy`, `:registers a +` et `wl-paste`. Dans Kitty, sélectionner avec Shift et la souris puis tester `Ctrl+Shift+c/v`. Dans Zellij, ouvrir le défilement avec le préfixe et `[`, copier avec `V` et `y`, quitter avec `:q`, puis relire avec `wl-paste`.
- **Propriété Wayland.** `unnamedplus` cible le presse-papiers système et laisse les registres nommés disponibles. Dans la VM, `wl-copy` a maintenu les copies de Neovim après fermeture. Une copie appartenant à Firefox a disparu en fermant le navigateur. Coller avant de fermer l’application source. Aucun historique permanent ne collecte le contenu du presse-papiers.
- **Git et Codex.** Dans un dépôt jetable, contrôler `git config --get init.defaultBranch`, `git var GIT_EDITOR` et `git config --get merge.tool`. Vérifier l’édition de commit et la résolution d’un conflit avant de valider la fusion. Pour le test connecté de Codex, choisir un exemple public enregistré et sélectionner quelques lignes avec `V`, puis `Espace ae`. Contrôler le fichier et la plage, lire la proposition et vérifier que le fichier reste inchangé avec `git diff`.

## Feishin et PipeWire

Le test de profil vierge vérifie les deux exécutables, le module PAM du trousseau, les raccourcis et l’absence de lancement automatique dans Sway. En VM QEMU sans carte son, Feishin 1.17.0 a démarré avec le thème clair via `Super+m`. Depuis un autre bureau, le même raccourci a redonné le focus à la fenêtre initiale. Le profil de test `~/.config/feishin` était en mode `0700`. Sur cette première ouverture, Feishin a demandé un redémarrage de l’application pour synchroniser le style de la barre de titre (`window_window_bar_style`).

Les quatre touches ont produit les commandes `playerctl` attendues dans les événements Sway. La sortie virtuelle de PipeWire 1.6.12 a restitué un FLAC local de 440 Hz, mesuré sur 144 000 échantillons à 48 kHz avec le moniteur de sortie. Ce contrôle indépendant ne valide ni une connexion au serveur personnel ni les haut-parleurs du Framework. Le trousseau de la VM a été déverrouillé avec le mot de passe du compte de test.

Pour contrôler la lecture sur la machine cible, utiliser un terminal de la session Sway sans `sudo`.

- Après connexion, vérifier que Feishin est fermé. Lancer `Super+m`, passer sur un autre bureau et refaire `Super+m`. La fenêtre initiale doit reprendre le focus. `swaymsg -t get_tree | jq '.. | objects | select(.app_id? == "feishin") | {app_id, shell, focused}'` doit montrer une fenêtre Wayland `xdg_shell` avec le focus.
- Ajouter [le serveur dans Feishin](../README.md#musique-avec-feishin), lancer un album et exécuter `playerctl -l` pour identifier les lecteurs MPRIS disponibles. `playerctl --player=Feishin status` doit passer de `Playing` à `Paused` avec la touche lecture/pause. Tester les deux changements de piste, y compris depuis Firefox.
- Pendant la lecture, `wpctl status` doit afficher un flux audio et une sortie. Comparer les haut-parleurs et le casque. Si le clavier de l’hôte intercepte une touche, essayer directement `playerctl --player=Feishin play-pause`, `previous` ou `next` pour isoler le problème.
- Quitter complètement Feishin puis le rouvrir. Vérifier que le serveur est toujours proposé. Si le mot de passe n’est pas conservé, vérifier **Save Password**, le déverrouillage du trousseau de connexion et la présence de `org.freedesktop.secrets` dans `busctl --user list`. Ne pas publier les fichiers de profil ni les journaux contenant des informations de connexion.

## Fond et verrouillage

Dans un terminal de la session Sway, sans `sudo`, comparer le chemin renvoyé par `readlink` avec celui de chaque écran dans `awww query`.

```bash
readlink -f /etc/wallpapers/mars-express.jpg
sha256sum /etc/wallpapers/mars-express.jpg
systemctl --user status sway-session.target wallpaper.service swayidle.service
systemd-inhibit --list | grep swayidle
awww query
```

L’empreinte doit correspondre à celle de `modules/desktop.nix`. Les trois unités doivent être actives. Vérifier la présence de l’inhibiteur de type `delay` pour la veille. L’unité `swaylock.service` ne tourne que pendant le verrouillage. Passer sur un bureau vide avec `Super+8` pour voir le fond sans fenêtre devant. `Super+Tab` ramène au bureau précédent.

- Verrouiller depuis un bureau occupé avec `Super+Échap`. L’image doit remplir l’écran et rester fixe, sans texte ni cercle pendant la saisie. Taper le mot de passe puis `Entrée` pour retrouver les fenêtres.
- Laisser la session inactive dix minutes et vérifier le même comportement. Un média ou une application qui inhibe la veille peut fausser l’essai.
- Après avoir sauvegardé son travail, lancer `systemctl suspend`. Au réveil, seule l’image doit être visible jusqu’au déverrouillage.

## Première session dans VirtualBox

| Essai | Manipulation et critère |
|---|---|
| Avant de redémarrer | Depuis le clone dans le home, exécuter `sudo nixos-rebuild build -I nixos-config="$PWD/configuration.nix"`. Attendre le succès, puis utiliser `boot` et redémarrer selon le README. Garder la génération KDE. |
| Connexion et secours | TTY1 demande le mot de passe de `leona`. Après connexion, Kitty + Zellij prennent le bureau. Vérifier `Super+Shift+e` puis `Entrée`. Sway doit rendre la main au shell de TTY1. Contrôler que `systemctl --user is-active sway-session.target wallpaper.service swayidle.service` affiche trois fois `inactive`. Taper `sway` pour repartir. TTY2, un shell ouvert dans Kitty et une session SSH éventuelle ne doivent pas lancer Sway. |
| Tiling et apparence | `Super+b` ouvre Firefox à gauche du terminal initial. Fermer Firefox avec `Super+Shift+q` : Kitty reprend toute la surface. Ouvrir Wofi, Mako et une deuxième fenêtre. Vérifier la lisibilité du focus, des menus et du texte sur l'image dans Kitty, Zellij et Neovim. |
| Clipboard et captures | `printf 'devbook' \| wl-copy` puis `wl-paste` doit rendre `devbook`. Dans Neovim, copier une ligne avec `yy` et la coller dans Firefox. Vérifier aussi le sens inverse. `Shift+Impr. écran` puis `wl-paste --list-types` doit proposer `image/png`. `Super+Impr. écran` doit créer un PNG dans `~/Pictures/Screenshots`. |
| Notifications et polkit | `notify-send Devbook Test` envoie une notification temporaire à Mako. Depuis un terminal de la session, `pkexec id` doit ouvrir la demande d'authentification puis afficher l'identité root après validation. |
| Firefox | Dans `about:support`, vérifier « Window Protocol » Wayland, puis `about:policies` et `about:addons` pour Vimium. Essayer un téléchargement, l'ouverture d'un PDF et le sélecteur de fichiers. Tester la lecture Navidrome, le micro et le partage d'un écran sur Discord Web en autorisant uniquement les périphériques voulus. |
| Audio | `wpctl status` liste sorties et entrées. Essayer volume, silence et casque. |
| Docker et récupération | Tester `sudo docker version`, `sudo docker compose version` et `sudo lazydocker`. Vérifier ensuite une fois l'accès à la génération KDE dans GRUB avant de valider la migration. |

## Si une étape coince

- **Écran noir après le mot de passe.** Aller sur TTY2 et lire `journalctl -b -p warning`. Si Sway a quitté, essayer depuis TTY1 `sway -d > ~/sway.log 2>&1`, qui conserve ses diagnostics. Après sa sortie, lire `nvim ~/sway.log`. Vérifier le contrôleur VirtualBox VMSVGA et l'accélération 3D VM arrêtée. À titre d'essai ponctuel sur la VM, `WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1 sway` teste le rendu logiciel. Si Kitty seule échoue, essayer dans un shell de la session Wayland `LIBGL_ALWAYS_SOFTWARE=1 kitty`. Ne conserver les réglages d'invité que sur la VM.
- **Résolution ou presse-papiers hôte/invité.** `swaymsg -t get_outputs` liste sorties et modes réels. Tester le redimensionnement de la fenêtre VirtualBox et le réglage de presse-papiers bidirectionnel. Comparer au test intra-invité `wl-copy` / `wl-paste`. Le partage VirtualBox dépend de sa version, de la session et des Guest Additions. Conserver la configuration d'invité déjà validée dans la VM. Si elle en a besoin, évaluer localement `virtualisation.virtualbox.guest.enable = true;`. Tester le changement dans une nouvelle génération.
- **Fond absent.** Lire `journalctl --user -b -u wallpaper.service`. Le service vérifie que Sway répond avant de lancer awww. Tester `swaymsg -t get_version` puis comparer `systemctl --user show-environment | grep -E '^(SWAYSOCK|WAYLAND_DISPLAY)='` avec les variables du terminal. Si la cible est inactive, vérifier qu'un éventuel `~/.config/sway/config` inclut `/etc/sway/config.d/nixos.conf`. Après activation d'une nouvelle génération, se reconnecter. Pour réappliquer le fond à tous les écrans, lancer `systemctl --user restart wallpaper.service` puis `awww query`.
- **Verrouillage automatique absent.** Utiliser `Super+Échap` avant de quitter l’écran. Consulter `journalctl --user -b -u swayidle.service -u swaylock.service`. Si le raccourci échoue, rester devant la machine et essayer `swaylock --config /etc/devbook/swaylock/config` directement depuis un terminal Sway. Un verrou réussi doit cacher les fenêtres et demander le mot de passe à la reprise.
- **Dialogue Polkit absent.** Vérifier `pgrep -af '^soteria$'` et `journalctl -b -u polkit.service`. Une nouvelle connexion doit démarrer un seul agent depuis Sway. Un rechargement de la configuration ne relance pas les commandes `exec`.
- **Partage d'écran ou sélecteur absent.** `echo "$XDG_CURRENT_DESKTOP"` doit inclure `sway`. Dans la session, `systemctl --user status pipewire wireplumber xdg-desktop-portal xdg-desktop-portal-wlr xdg-desktop-portal-gtk` contrôle les services après une demande de partage ou de fichier. Vérifier qu'une configuration personnelle Sway inclut `/etc/sway/config.d/nixos.conf`.
- **Configuration différente du dépôt.** `ls -l ~/.config/kitty/kitty.conf` distingue le fichier personnel du lien déclaratif. `fc-match "Cascadia Mono"` identifie la police choisie. Pour les sites qui imposent leur propre apparence, vérifier aussi leur réglage de thème.
- **Sur le Framework.** Tester capot, seconde sortie vidéo et touches Fn sur le matériel. `brightnessctl -l` liste les contrôleurs exposés, `powerprofilesctl list` les profils disponibles, `nmcli device wifi list` les réseaux visibles. Dans une VM en NAT, l'invité voit en général un adaptateur Ethernet virtuel. Pour du matériel Bluetooth présent, ajouter localement `hardware.bluetooth.enable = true;`, reconstruire et utiliser `bluetoothctl` pour l'appairage. Tester le casque dans `wpctl status`. Les données de batterie et la luminosité dépendent également du matériel présenté.

Le retour depuis GRUB et la restauration du profil de démarrage sont détaillés dans le [README](../README.md). Les essais de disque partagé, de dual boot et de sauvegarde sont réservés au [guide du Framework](migration.md).
