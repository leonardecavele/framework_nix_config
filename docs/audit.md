# Audit technique

Voir aussi l’[audit de Framework Settings et du poste](framework-settings-audit.md) pour les résultats récents et les limites des essais matériels.

Les chemins et identifiants ci-dessous suivent le [renommage du poste](migration.md#renommage-du-poste) pour faciliter la reproduction. Les mesures restent celles des révisions indiquées.

[Complément du 13 décembre 2026 sur le terminal, Neovim et Codex](#environnement-de-développement-du-13-décembre-2026)

## Audit du 12 décembre 2026

**Bilan.** Aucun défaut critique identifié. La priorité était de maintenir le verrouillage automatique après la perte du processus de surveillance. Un autre problème reproduit concernait l’agent Polkit, qui finissait en échec avant de pouvoir demander un mot de passe.

Les références de départ correspondent aux [51 fichiers de la révision ede6d228](https://github.com/leonardecavele/framework_nix_config/tree/ede6d228c08c2c891e71680fadbf4ae4a3488969). Les lignes de correction désignent la version livrée avec ce rapport. L’examen couvre les modules et exemples Nix, tous les fichiers natifs de `config/`, les quatre modules Lua de l’éditeur, les tests, les programmes d’exemple, les guides, le canal et les exclusions Git. Le fichier matériel privé est absent du dépôt.

## Constats et corrections

### Priorité haute

**Perte silencieuse du verrouillage automatique.** Dans `config/sway/config:2,22,27`, un seul `exec` lançait swayidle à l’ouverture de Sway. Dans une VM jetable, après `pkill -TERM -x swayidle` et six secondes d’attente, il ne restait aucun surveillant. Le raccourci manuel restait disponible mais le délai et la préparation à la veille dépendaient du processus disparu.

`modules/desktop.nix:3-4,89-110` et `config/sway/config:26` confient la surveillance à une unité utilisateur relancée après deux secondes. L’unité de verrouillage est distincte pour éviter que le redémarrage du surveillant emporte un verrou actif. Le raccourci, le délai de 600 secondes et `before-sleep` demandent le même service. Le client attend que swaylock se détache après verrouillage. Le test a retrouvé un seul surveillant avec un nouveau PID, et les mêmes processus swaylock avant et après le redémarrage du surveillant. Un arrêt administratif explicite de l’unité reste possible. **Ne pas provoquer cette panne sur un poste laissé sans surveillance.**

### Priorité moyenne

| Référence initiale | Reproduction, cause et effet | Correction et contrôle |
|---|---|---|
| `modules/desktop.nix:49`, `config/sway/config:19-22` | Démarrer Sway dans une session PAM neuve et consulter `journalctl --user -b -u polkit-soteria.service`. Le gestionnaire utilisateur ne fournissait pas l’identité de session attendue. Message `Could not get XDG session id`, puis `NRestarts=18` et `start-limit-hit`. | Sway lance Soteria dans la session de connexion, sans règle d’autorisation supplémentaire. Voir `modules/desktop.nix:22,51-52` et `config/sway/config:21`. Le journal de Sway confirme l’enregistrement de l’agent, unique après rechargement et reconnexion. |
| `config/sway/config:29-32`, `modules/desktop.nix:86-102` | Confirmer la sortie, puis examiner `journalctl --user -b -u wallpaper.service -u sway-session.target`. Sur le banc, la disparition de Wayland précédait l’arrêt des clients. awww terminait par `SIGABRT` avec un dump, la cible Sway restait active et les services tentaient une reprise à vide. | `config/sway/config:28-31` attend l’arrêt de la cible avant de quitter Sway. Deux sorties confirmées ont retiré le socket awww et arrêté les deux services proprement. Annuler par `Échap` les laisse actifs. En cas de panne brutale, `ExecCondition` vérifie encore que Sway répond avant une relance. |
| `tests/fresh-install.sh:45-48,56,65-66`, `tests/python-debug.lua:1-32` | Remplacer `main.c:7` par `missing.c:999` dans une copie. GDB signale le fichier absent mais sort avec le code 0. L’ancienne suite affichait quand même le succès. Seul Python exerçait réellement le débogueur. | `tests/fresh-install.sh:52-61,68,77-78` exige une adresse résolue via l’API Python de GDB. La mutation sort désormais avec 1. `tests/debug.lua:1-51` pilote les quatre adaptateurs. Les essais natifs sont séparés du contrôle portable pour les environnements qui interdisent le traçage. |
| `modules/maintenance.nix:3-4`, `nixpkgs-channel:1`, `examples/c/shell.nix:1`, `examples/python/shell.nix:1`, `examples/rust/shell.nix:1` | Une URL dans `system.defaultChannel` initialise un abonnement. L’évaluation utilise déjà le Nixpkgs choisi par le canal ou `NIX_PATH`. Modifier `1344` en `0000` dans une copie du fichier suffit à reproduire une divergence. | `modules/maintenance.nix:2-11` compare la version évaluée et celle du dépôt. La copie a émis un avertissement avec les deux versions sans bloquer l’évaluation. Les shells conservent leurs propres entrées. Ce contrôle ne vérifie pas l’intégrité d’un arbre local modifié. |

**Premier terminal accaparé par l’assistant Zellij.** Avec la configuration initiale (`modules/terminal.nix:6-9`, `config/zellij/config.kdl:1-11`), la session `dev` et le nouveau layout pouvaient ouvrir une fenêtre flottante `Welcome to Zellij` au premier plan. La séquence de division ne créait alors aucun panneau. Masquer les astuces seules laissait l’assistant de configuration. Le réglage `ZELLIJ_DESKTOP_INTEGRATION=off` et les deux options KDL de démarrage évitent les sollicitations de remplacement du terminal et les panneaux d’information. Kitty reste le terminal du bureau. Dans un profil vierge, `zellij --session dev action dump-layout` a confirmé le focus sur le shell. Une commande saisie y a été exécutée. `Ctrl+Espace` puis `s` a créé un partage 50/50 et `v` a divisé une colonne 68 % en deux colonnes de 34 % dans le layout de développement. Le contrôle KDL de `tests/fresh-install.sh:47-48` utilise le parseur livré. Une copie syntaxiquement invalide a fait échouer la suite avec le code 1. Les réglages corrigés sont dans `modules/terminal.nix:6-11` et `config/zellij/config.kdl:4-5`.

### Priorité faible

- **Couverture de l’éditeur.** `tests/lsp.lua:45-61` acceptait toute définition non vide et comptait les URI d’un renommage. `tests/editor.lua:19-53` vérifiait le chargement de Blink. Les contrôles actuels exigent une définition dans `answer`, le nouveau texte dans les fichiers attendus et les raccourcis en insertion. Voir `tests/lsp.lua:45-71` et `tests/editor.lua:53-60`. Un raccourci concurrent sur `Ctrl+Espace` fait échouer la suite. Une erreur de syntaxe Lua produit aussi un échec grâce à `+cquit`, avec une borne de 240 secondes par invocation.
- **Dépendance redondante.** `modules/editor.nix:16-23` demandait explicitement `nvim-nio`, déjà fourni par `nvim-dap-ui` dans [Nixpkgs, lignes 3352 à 3356](https://github.com/NixOS/nixpkgs/blob/c8885d2a398f53541d10ffc942829889bb43c941/pkgs/applications/editors/vim/plugins/overrides.nix#L3352-L3356). Retrait de la déclaration en double. `require("nio")` et les panneaux DAP fonctionnent toujours. Le profil logiciel garde la même taille.
- **Commande Zellij périmée.** Dans `docs/shortcuts.md:43`, `zellij --session projet --layout dev` visait une session existante. Avec le seul `dev` actif, Zellij 0.46.0 indiquait `Session 'projet' not found`. La commande documentée utilise maintenant `--new-session-with-layout dev`. `zellij --session projet action dump-layout` a confirmé les deux colonnes 68/32 et la barre compacte.

## Mesures comparatives

Les mesures « avant » viennent du dépôt initial. Les mesures « après » utilisent les correctifs de session et d’éditeur. Les contrôles de fermeture de session et de démarrage de Zellij ont été réalisés séparément après les chronométrages. Les tailles correspondent aux constructions complètes. La configuration finale a ensuite été rejouée avec le test de profil et un démarrage graphique de contrôle. Aucune mesure ne provient du Framework ou de VirtualBox.

### Démarrage de l’éditeur

Hôte Linux x86-64, Neovim 0.12.7 du profil construit, sans interface graphique ni serveur de langage en cours de chargement. Deux séries par version dans l’ordre avant, après, après, avant. Chaque série utilise un home temporaire, une première exécution écartée, puis 25 processus. Chronomètre monotone jusqu’à la sortie, temps CPU utilisateur + système et pic RSS par `wait4`. Les intervalles donnent les deux médianes de série. Les caches disque de l’hôte n’ont pas été vidés.

| Mesure | Avant | Après |
|---|---:|---:|
| `nvim --headless +qa!` | 37,93–38,58 ms | 36,45–37,69 ms |
| 95e centile du même essai | 44,86–57,45 ms | 40,19–42,74 ms |
| Temps CPU du même essai | 37,54–38,27 ms | 36,17–37,40 ms |
| Pic RSS du même essai | 17 488–17 560 Kio | 17 508–17 576 Kio |
| `nvim --clean --headless +qa!` | 20,64–22,32 ms | 19,99–21,05 ms |
| `nvim --headless README.md +qa!`, fichier vide | 62,79–63,54 ms | 58,82–59,02 ms |

Le témoin `--clean` varie lui aussi. Ces données ne permettent pas d’attribuer un gain au retrait de la déclaration redondante. `--startuptime` donne 16,3 à 18,3 ms pour `require("framework")` après correction, dont 5,9 à 7,9 ms pour `framework.debug` avec ses dépendances. Aucun gestionnaire de chargement différé ajouté. Ces durées excluent l’indexation d’un vrai dépôt et le premier affichage interactif.

### Système et bureau

Une session par version dans QEMU 11.1.2, émulation TCG, 3 vCPU, 3 500 Mio, Sway headless, Pixman, 1 280 × 720, Kitty et Zellij `dev`. Racine tmpfs, store 9p en lecture seule, sans carte réseau, NetworkManager désactivé uniquement dans la VM. L’agent de test et les processus de mesure sont inclus. Mesure mémoire 40 s après disponibilité du fond. CPU sur les 20 s suivantes, à partir de `/proc/stat` et des compteurs de processus. Les RSS partagent des pages et ne doivent pas être additionnés.

| Mesure | Avant | Après |
|---|---:|---:|
| `systemd-analyze time`, noyau + initrd + espace utilisateur | 38,958 s | 41,267 s |
| Espace utilisateur seul | 22,949 s | 23,212 s |
| Premier `awww query` réussi depuis le début du banc de connexion | 17,2 s | 16,3 s |
| Mémoire utilisée selon `free -k` | 548 956 Kio | 606 460 Kio |
| RSS Kitty / serveur Zellij / Sway | 190 208 / 49 908 / 35 956 Kio | 190 360 / 49 844 / 36 192 Kio |
| RSS Soteria | agent en échec | 138 772 Kio |
| CPU occupé sur l’ensemble des vCPU | 3,47 % | 3,05 % |
| Zellij en proportion d’un vCPU | 1,34 % | 1,04 % |
| Fermeture Nix du système, taille NAR | 10 409 169 240 octets, 1 274 chemins | 10 409 171 000 octets, 1 275 chemins |
| Fermeture du profil `sw` | 9 447 536 496 octets | 9 447 536 496 octets |

L’agent Polkit fonctionne désormais et reste résident. La différence de mémoire totale est de 56 Mio environ. L’écart de démarrage provient surtout du noyau et de l’initrd dans ces deux essais. Le nombre d’essais, le rendu logiciel, les accès 9p et la charge variable de l’hôte excluent une conclusion sur la vitesse du portable. Les tailles NAR mesurent les chemins référencés, indépendamment de la déduplication physique.

`nix path-info -rs` et `nix why-depends` relient LLVM 21 à clang-tools et LLVM 23 à rustc via Clippy. Parmi les gros chemins figurent rustc (1 111 915 432 octets), les bibliothèques Clang (872 290 976), la documentation Rust (752 979 200) et les voix MBROLA (675 969 496 via speech-dispatcher). La documentation hors ligne et l’accessibilité ont été conservées. Aucune raison mesurée de supprimer un compilateur ou de désactiver un service d’accessibilité.

## Exécution, sécurité et reprise

### Construction et configuration

- `configuration.nix:3-11,13-30` importe six modules par fonction et le matériel local. Le dépôt ne contient ni UUID ni réglage d’invité actif. La session, les applications et les outils sont séparés. Les neuf fichiers utilisateur déclarés par `modules/terminal.nix` passent par `/etc/framework`. Deux shells de connexion ont produit les huit mêmes liens en présence d’un thème Yazi personnel. Un second essai a conservé un lien personnel cassé. Il faut examiner les conflits existants avec `ls -l` avant toute migration, car ils ont volontairement priorité.
- Deux évaluations du système final ont donné la même dérivation et deux constructions ont rendu le même chemin. Le second appel réutilise le store. Cela vérifie la stabilité des entrées, sans prouver une reconstruction bit à bit depuis les sources. L’évaluation utilise un matériel x86-64 factice et une racine tmpfs. Seul le banc de construction neutralise le parallélisme du générateur de manuel et le sandbox du Nix hôte, faute de sockets Unix et de privilèges dans cet environnement. Le système livré conserve `sandbox = true`, `sandbox-fallback = false`, `require-sigs = true`, le cache officiel et `trusted-users = root`.
- `modules/desktop.nix:3-12` dans la révision de départ fixe le JPEG et le XPI par SHA-256. Les deux empreintes du store ont été recalculées et correspondent. Une disparition des URL peut encore bloquer une première construction sans cache. La version installée continue de fonctionner hors ligne. Ne jamais accepter automatiquement une nouvelle empreinte.
- `modules/development.nix:3-21`, `modules/editor.nix:3-34` et les trois `shell.nix` fournissent leurs dépendances au bon niveau. Les parseurs et plugins proviennent de Nixpkgs. Blink utilise Lua sans téléchargement. Rust utilise les sources du store. Le Python de debugpy est indépendant de l’interpréteur du projet. Les outils système ne remplacent ni les fichiers de verrouillage ni les dépendances privées d’un projet.

### Session et droits

- L’inclusion NixOS dans `config/sway/config:4` importe `WAYLAND_DISPLAY` et `SWAYSOCK` avant de demander `sway-session.target`. La cible veut le fond et la surveillance. `PartOf` propage l’arrêt. Le fond attend `READY=1` avant `awww img`, avec un délai de 30 s et relance sur échec. La surveillance redémarre même après un signal de terminaison ordinaire. Le verrou est lancé à la demande. Les services ne dépendent pas du réseau. Les rechargements de Sway et deux redémarrages des services ont laissé un seul awww, un seul swayidle, un seul Mako et un seul agent Soteria.
- Le retour sur TTY1 après la sortie de Sway est le comportement prévu dans `modules/desktop.nix:25-36`. **Quitter Sway laisse le shell connecté.** Verrouiller avec `Super+Échap` ou fermer aussi le shell pour se déconnecter. Le raccourci de sortie normal arrête la cible Sway. Une sortie directe par IPC ou un crash peut laisser une cible active. Les deux services ont pu redémarrer à la connexion suivante. La cible générique `graphical-session.target`, également utilisée par le portail, est restée active dans la VM avec gestionnaire utilisateur persistant. Aucun arrêt global des autres sessions n’a été ajouté.
- Le banc PAM en arrière-plan a émis `Failed to find session` dans swayidle. La recherche de session logind et la souscription à `PrepareForSleep` sont distinctes dans swayidle 1.9.1, `main.c:429-490`. Le message était absent à l’ouverture avec le type de session Wayland. L’inhibiteur `sleep/delay` a été observé et le test de veille a été fait depuis une session déverrouillée. Un inhibiteur retarde la veille pendant une durée limitée. Il ne garantit pas la protection si le compositeur, PAM ou le verrou échoue.
- `configuration.nix:13-15,22-25` active NetworkManager et le pare-feu. L’évaluation ne publie aucun port ou intervalle TCP/UDP et désactive SSH. Dans la VM hors réseau, `ss -lntup` ne listait aucun service. Ce résultat exclut NetworkManager, les interfaces réelles et les conteneurs en activité. `leona` appartient à `wheel` et `networkmanager`, sudo demande un mot de passe. Modes observés dans la VM pour le home, `/etc/shadow`, `/etc/sudoers` et `/etc/framework` respectivement `0700`, `0640 root:shadow`, `0440 root:root` et `0555 root:root`.
- `modules/development.nix:23-26` conserve Docker à la demande. Socket actif, démon inactif au repos, `/run/docker.sock` en `0660 root:docker`. `docker version` est refusé à l’utilisateur et `docker compose version` fonctionne. Le [groupe Docker](https://docs.docker.com/engine/install/linux-postinstall/) donne des droits équivalents à root. Garder la validation sudo et examiner [les règles réseau des conteneurs](https://docs.docker.com/engine/network/packet-filtering-firewalls/) avant de publier des ports.
- `modules/desktop.nix:72-84` déploie Vimium via une [politique Firefox désactivable](https://mozilla.github.io/policy-templates/#extensionsettings). Dans un profil vide hors ligne, `extensions.json` contenait l’identifiant attendu, la version 2.4.2, `active=true`, `signedState=2`. Le manifeste autorise tous les sites, l’historique, les onglets, les favoris et le presse-papiers. Conserver cette extension pour la navigation clavier implique de réexaminer ses droits à chaque mise à jour. La politique fixe le paquet initial et ne fige pas toutes les mises à jour ultérieures du profil. Les mises à jour du navigateur passent par Nixpkgs.
- Gitleaks n’a signalé aucun secret dans les fichiers ni dans l’historique local de `main` analysé. Le matériel, les clés et identifiants doivent rester hors du dépôt et du store. Le clone importé par root est une entrée privilégiée. Relire le diff, vérifier son propriétaire, les liens d’import et l’URL du canal avant tout rebuild avec sudo. La procédure ISO de `docs/migration.md:39-74` utilise une copie issue de Git sous `/etc/nixos`.

### Neovim et ergonomie

- `config/nvim/lua/framework/init.lua:16-30` et `lsp.lua:1-49` utilisent `vim.treesitter.start` et les API natives `vim.lsp.config` et `vim.lsp.enable`. `:checkhealth vim.deprecated` n’a détecté aucun appel obsolète lors du contrôle au démarrage. Il ne couvre pas tous les chemins différés. Les dix parseurs et leurs requêtes de coloration se chargent. Les serveurs Bash, Lua et Nix ont réellement formaté des tampons. fzf-lua a listé les sources dans la VM puis rendu la fenêtre initiale.
- clangd a fourni les définitions et éditions de renommage dans trois fichiers par langage. rust-analyzer et BasedPyright en ont fourni dans deux. Les quatre essais couvrent suggestions, diagnostic après erreur volontaire et formatage. Les essais spécifiques couvrent la navigation vers les sources standard Rust, une action rapide Ruff et la sélection du Python système, d’une `.venv` imbriquée et d’une venv active. Les réponses LSP sont inspectées en mémoire. Le test ne valide pas toute l’interface de renommage.
- `config/nvim/lua/framework/debug.lua:1-45` configure GDB, rust-gdb et debugpy. En VM, les trois exécutables natifs compilés avec symboles ont atteint la ligne attendue, avec `value == 42`, puis ont repris et fermé les panneaux. Les adaptateurs C et Rust ont émis un avertissement de lenteur sous émulation avant de réussir. Le même contrôle Python a réussi avec et sans venv. Le choix du chemin interactif de l’exécutable reste manuel lors du débogage normal.
- Comptage par mode dans `config/sway/config:23-86` et `config/zellij/config.kdl:8-28` de départ, 59 combinaisons Sway et 16 Zellij, sans doublon dans un même mode. Sway utilise Super, Zellij démarre verrouillé et réserve `Ctrl+Espace`. Blink libère cette combinaison, ouvre avec `Alt+/` et accepte avec `Ctrl+y`. Utiliser Alt gauche, Alt droite servant à Compose. Les touches F5 et F10 à F12 peuvent nécessiter Fn selon le firmware. La capture par l’hôte VirtualBox reste à vérifier.
- Contrôle des réglages natifs de Bash, Kitty, Mako, btop, Lazygit, Wofi et Yazi. Les fichiers TOML et YAML se lisent sans erreur. Deux connexions Bash ont conservé un seul `framework_prompt`. Le bloc de démarrage généré a été exécuté deux fois avec des commandes `tty` et `sway` simulées. Un lancement sur TTY1 pour le compte prévu, aucun sur TTY2, sous SSH, avec un affichage existant, pour un autre compte ou avec le garde déjà posé. Firefox réel à gauche de Kitty, notification envoyée et aller-retour du texte via `wl-copy` puis `wl-paste` dans la VM. L’aspect de toutes les interfaces n’a pas été validé visuellement.

## Tests exécutés et reproduction

Le banc est temporaire, hors du système installé. Un essai du lanceur de VM a échoué avant Sway en chargeant `/etc/set-environment` avec `nounset`. Il a été rejoué en chargeant l’environnement avant ce mode strict, comme le fait le script du dépôt. Aucun rebuild avec activation sur le poste, aucune suppression de génération, aucun changement de canal de la machine. Le rapport sépare les essais du dépôt des mesures ponctuelles en VM.

| Essai | Résultat et limites |
|---|---|
| `bash tests/fresh-install.sh ./result` | Réussi sur le profil initial puis plusieurs fois sur le profil corrigé, avec home neuf, `env -i`, profil système seul et Cargo hors ligne. Les exemples compilés donnent 42. `cargo test --frozen` compile mais découvre zéro test Rust. L’assertion du programme, `cargo run` et les essais de l’éditeur apportent la couverture effective. |
| Trois `nix-shell --pure` et trois shells ordinaires | CMake Debug, zlib 1.4, Rust avec OpenSSL 3.5.9, Clippy, rustfmt et Python avec SQLite 3.54.1. Tests LSP des quatre langages dans les shells ordinaires, débogage Python avec venv active. |
| Régressions injectées dans des copies temporaires | Point d’arrêt absent accepté avant, refusé après. Fichier Lua invalide, mappage en insertion sur `Ctrl+Espace` et délai de 900 s dans une copie de l’unité ont tous produit le code 1. Restaurer l’unité a rendu le code 0. |
| Bureau Wayland hors ligne | `sway --validate`, fond sur la sortie virtuelle, comparaison pixel par pixel avant et après arrêt forcé du démon, reprise du surveillant, redémarrages et reconnexion. Un premier sondage par nom de processus a échoué à cause des exécutables enveloppés par Nix. Le contrôle a été rejoué par unité et ligne de commande. |
| Verrouillage | `Super+Échap` puis saisie, mot de passe faux, déverrouillage, inactivité forcée puis essai réel de 600 s. Session encore ouverte à 590 s, premier relevé actif à 601 s. Captures identiques entre verrou manuel, frappe et inactivité. Après une erreur, la capture reste identique. Le JPEG est commun, avec un léger écart de rééchantillonnage entre bureau et verrou, 0,57 niveau sur 255 en moyenne sur 30 383 octets échantillonnés. |
| Veille simulée | Dans la VM uniquement, `pm_test=freezer` et observation avant l’entrée dans le service de veille. Verrou absent au départ, présent avant le gel et toujours actif au retour. Même capture qu’avec le raccourci manuel, puis déverrouillage réussi. Aucun essai de sommeil physique. |

Les commandes suivantes reproduisent les contrôles statiques depuis la racine du dépôt. Les outils supplémentaires ont été construits depuis la publication épinglée, sans les ajouter au profil. Lancer les vérifications séparément pour lire tous les diagnostics.

```bash
nix-shell -p statix deadnix shellcheck luajitPackages.luacheck nixfmt stylua gitleaks
git ls-files -z '*.nix' | xargs -0 -n1 nix-instantiate --parse >/dev/null
statix check .
deadnix --fail .
git ls-files -z '*.nix' | xargs -0 nixfmt --check
stylua --check --indent-type Spaces --indent-width 2 config/nvim tests
luacheck config/nvim tests --std luajit --globals vim
shellcheck tests/fresh-install.sh
shellcheck -s sh config/sway/place-browser.sh
zellij --config "$PWD/config/zellij/config.kdl" setup --check
gitleaks dir --redact .
gitleaks git --log-opts=main --redact .
```

- **Sans erreur** sur les dix analyses syntaxiques Nix, Deadnix, Luacheck, les contrôles syntaxiques shell, ShellCheck et le contrôle KDL. ShellCheck a aussi analysé le script Bash après substitution des chemins `@git@` et `@fzf@`, le bloc de connexion rendu et le corps du test avec `-e` et `system` fournis par son appelant.
- **Écarts de style conservés.** Statix retourne six avis `repeated_keys` aux lignes 13 de `configuration.nix`, 3 de `modules/terminal.nix` et 17, 25, 54 et 90 de `modules/desktop.nix`. Il propose de regrouper les chemins d’attributs. `nixfmt --check` signale sept fichiers (les trois `shell.nix`, `configuration.nix` et les modules desktop, editor et terminal). StyLua signale six fichiers (debug, lsp et python de l’éditeur et les trois tests Lua). Ces trois commandes sortent avec 1. Aucun reformatage général.

### Reprendre les mesures

Avec un résultat de construction disponible, les lectures suivantes ne déploient rien. Pour la mémoire et le CPU, comparer deux sessions identiques sur secteur, au même niveau de luminosité et avec les mêmes applications. Répéter plusieurs fois par machine.

```bash
bash tests/fresh-install.sh ./result
cat result/nixos-version
nix --extra-experimental-features nix-command path-info -S "$(realpath result)" "$(realpath result/sw)"
nix --extra-experimental-features nix-command path-info -rs "$(realpath result)" | sort -k2,2nr | head
trace=$(mktemp)
nvim --headless --startuptime "$trace" +qa!
tail "$trace"
systemd-analyze time
systemd-analyze critical-chain
systemctl --failed
systemctl --user --failed
systemctl --user status sway-session.target wallpaper.service swayidle.service
systemd-inhibit --list
free -k
ps -eo comm,rss --sort=-rss | head -20
vmstat 1 21
ss -lntup
```

Le [guide de vérification](verification.md) donne les commandes par langage et les exercices d’intégration. Les comparaisons de captures, injections de pannes, démarrages de VM et altérations de copies ont été réalisés sur un banc externe au dépôt. Le script de vérification du profil ne les reproduit pas.

## Maintenance et limites

- **Canal.** Publication `26.11.1344.c8885d2a398f`, révision Nixpkgs `c8885d2a398f53541d10ffc942829889bb43c941`. Comparer les versions de root et du compte avant un changement. Relire le diff de `nixpkgs-channel`, construire sans activer, rejouer les contrôles de profil et de session puis décider du déploiement. Un canal fixe exige une veille sur les correctifs, notamment Firefox. Garder `system.stateVersion` à sa valeur d’installation.
- **Récupération.** `modules/maintenance.nix:6-10` dans la version initiale active la déduplication et une collecte hebdomadaire. Le script généré appelle [nix-collect-garbage](https://nix.dev/manual/nix/stable/command-ref/nix-collect-garbage.html) sans option de suppression des générations. `modules/boot.nix:2-10` limite GRUB à huit entrées de générations. Les racines plus anciennes peuvent toujours prendre de la place. Vérifier `/boot`, `/nix` et les générations disponibles. Un retour arrière ne restaure ni les données utilisateur ni le contenu du dépôt. Les procédures de secours du [README](../README.md) ont été relues, aucun rollback n’a été exécuté.
- **VirtualBox.** Les réglages VMSVGA, Pixman, accélération 3D et Guest Additions restent limités au dépannage dans `docs/verification.md`. Contrôler démarrage EFI, changement de TTY, touches Super et Fn, redimensionnement, presse-papiers hôte/invité et réveil. Comparer le rendu logiciel à l’accélération disponible dans la VM. Aucun ralentissement propre à VirtualBox ne peut être déduit du banc QEMU.
- **Framework.** `.gitignore:1` exclut le matériel de chaque machine. Régénérer les montages et pilotes pour le portable, vérifier ESP, GRUB et Windows Boot Manager selon `docs/migration.md:29-89`. Tester GPU, écran externe à chaud, luminosité, Wi-Fi, Bluetooth, audio, autonomie, fermeture du capot et reprise avec le verrou actif. Vérifier sur le poste le dialogue Polkit, le partage d’écran, le sélecteur de fichiers, les sites et les éventuels conteneurs. Les mots de passe, les clés, les choix de disque et les dépendances propres aux projets restent personnels.

## Environnement de développement du 13 décembre 2026

Point de comparaison du complément, [main au commit c05924d](https://github.com/leonardecavele/framework_nix_config/tree/c05924d2d228a1243657bb0867d26e6fc5c69045). Les numéros du rapport du 12 concernent les révisions d’alors. Les mesures suivantes utilisent la même publication NixOS 26.11.1344.c8885d2a398f. Aucun changement de canal, matériel, GRUB, Docker, politique Firefox, verrouillage ou shell de projet.

### Choix et constats

| Priorité | Reproduction et cause | Décision |
|---|---|---|
| Moyenne | Dans Kitty sous Zellij, observer les touches reçues avec `:lua print(vim.fn.keytrans(vim.fn.getcharstr()))`. Les combinaisons Shift+F2, Shift+F6 et Alt+F7 arrivent comme F14, F18 et F55. Les seuls noms modifiés laissent les raccourcis inactifs. | `config/nvim/lua/framework/lsp.lua:57-62,100-105` reconnaît les deux formes dans Zellij. En dehors de Zellij, les équivalents numériques sont libres. Les raccourcis Vim restent disponibles. |
| Moyenne | Une modification externe peut faire diverger la plage demandée de la version lue sur disque. Un lancement automatique avec droits d’écriture risquerait aussi de modifier des fichiers avant revue. | `config/nvim/lua/framework/codex.lua:1-61` compare le buffer au fichier pour les demandes contextualisées et lance le CLI en lecture seule. La plage est une indication de lignes. L’intégration ne conserve aucun identifiant et n’applique aucune proposition. |
| Faible | L’ancienne invite montrait le chemin complet et omettait le statut zéro. Répéter une commande réussie, puis `false` et entrer dans un dépôt. | `config/bash/interactive.bash:7-32` affiche systématiquement le code et le dossier courant. Une interrogation Git en fonctionnement ordinaire, une seconde pour une révision détachée. Le premier shell de `dev` crée un témoin exclusif dans le répertoire d’exécution, propre au socket Sway. |
| Faible | Après fermeture de la source, `wl-paste` relit encore le texte copié dans Neovim, mais plus celui copié dans Firefox. Le propriétaire Wayland diffère. | Conserver `wl-clipboard` et `unnamedplus`. Un gestionnaire d’historique conserverait potentiellement des données sensibles. Coller avant de fermer Firefox. Voir les [contrôles graphiques](verification.md#contrôles-dans-la-session-graphique). |

**Navigation.** [zellij-nav.nvim](https://github.com/swaits/zellij-nav.nvim) et [smart-splits.nvim](https://github.com/smart-splits-nvim/smart-splits.nvim) ont été examinés. Le besoin se limite aux quatre directions avec un seul multiplexeur. Dans `config/nvim/lua/framework/init.lua:55-71`, Neovim utilise ses fenêtres locales, puis appelle `zellij action move-focus` de façon asynchrone uniquement au bord. Aucune surveillance, synchronisation d’état ou interception générale dans Zellij. Dans l’autre sens, le préfixe reste nécessaire pour protéger Readline, les applications terminal et le mode insertion. `config/zellij/config.kdl:27` utilise `EditScrollback` et l’éditeur système.

**Éditeur.** Les contrôles de `lsp.lua:40-88` changent le texte virtuel et l’ouverture automatique de Blink indépendamment. L’aperçu utilise la première réponse et ignore une réponse tardive si le curseur, le fichier ou la fenêtre ont changé. Le chemin Python est résolu à la demande. `shortcuts.lua` fusionne une courte liste native et les mappings actifs avec priorité au buffer. fzf-lua fournit aussi les commandes Ex. Aucun second moteur de recherche.

**Codex.** [codex.nvim](https://github.com/johnseth97/codex.nvim) fournit une intégration dédiée et [sidekick.nvim](https://github.com/folke/sidekick.nvim) couvre plusieurs assistants. Les cinq commandes voulues tiennent dans un module Lua avec le terminal natif et les [arguments du CLI](https://developers.openai.com/codex/cli/reference/). Lancement par liste d’arguments, sans interprétation shell, avec la racine du projet. Les actions sur un fichier enregistré demandent des propositions à relire. Aucun de ces plugins communautaires n’a été ajouté.

**Dépendances.** Ajout de bat, Macchina, Codex et catppuccin-nvim via Nixpkgs. Git vient désormais de `programs.git` dans `modules/development.nix:3-10`. Retrait de la déclaration redondante du paquet, du script de prompt Git et de l’alias `vim`. Aucun nouvel installateur ou service permanent. Les deux valeurs de transparence de `config/kitty/kitty.conf:6,29` passent à 0,92.

### Mesures avant et après

Temps muraux en millisecondes sur le même hôte Linux x86-64, hors rendu graphique. Pour chaque ligne, 50 lancements de chaque version en alternant l’ordre après deux échauffements. Médianes et 95e centiles, chronométrés autour de chaque processus avec une horloge monotone. Les chiffres mesurent le lancement et la sortie. Une VM logicielle partageait l’hôte. Ils ne prédisent ni la latence du GPU ni celle du clavier sur le Framework.

| Processus | Médiane avant | Après | P95 avant | Après |
|---|---:|---:|---:|---:|
| Neovim, cache réutilisé | 34,12 | 35,73 | 48,38 | 61,26 |
| Neovim, nouveau dossier personnel à chaque fois | 32,51 | 40,80 | 45,49 | 58,91 |
| Bash interactif, avant expansion de l’invite | 17,83 | 16,44 | 23,89 | 22,95 |
| Bash avec première invite Git | 22,48 | 19,18 | 31,39 | 24,27 |
| Panneau suivant de la même session, invite comprise | 22,18 | 18,66 | 29,01 | 24,19 |
| Premier shell de session, invite comprise | 23,35 | 22,56 | 29,71 | 27,93 |

Pour reproduire, comparer les binaires de deux générations construites avec le même matériel de test. Lancer `nvim --headless +qa!` sans fichier. Utiliser un répertoire Git neuf sur `main`, un environnement vide avec le profil de chaque génération dans le `PATH`, un home temporaire, `TERM=xterm-256color` et `HISTFILE=/dev/null`. Mesurer `bash --noprofile --rcfile "$system/etc/bashrc" -ic 'declare -F framework_prompt'` avec `__ETC_PROFILE_DONE=1`. Pour inclure l’invite, ajouter `&& true && framework_prompt && : "${PS1@P}"` à la commande interne. Pour Macchina, fixer `ZELLIJ_SESSION_NAME=dev`, `XDG_CONFIG_HOME=$system/etc/framework` et un `XDG_RUNTIME_DIR` temporaire. Changer le nom de `SWAYSOCK` pour chaque première session et le conserver pour les divisions.

La fermeture transitive mesurée par `nix path-info -S` passe de 10 409 912 944 à 11 117 818 912 octets, soit **+675,11 Mio**. Parmi les chemins de la fermeture de Codex, ceux absents de l’ancienne génération représentent 663,95 Mio. Ces tailles NAR ne mesurent ni l’occupation réelle après déduplication ni la mémoire résidente.

### Contrôles effectués pour ce complément

- **Construction.** Évaluation avec racine tmpfs x86-64. Le premier essai standard sur l’hôte échoue sur `socket.AF_UNIX` dans le moteur Python du manuel, même avec un seul cœur. Construction complète sur l’hôte avec le générateur séquentiel du banc. Réalisation de la dérivation standard inchangée dans QEMU hors réseau avec un store temporaire et un noyau invité autorisant les sockets. Un second appel a retrouvé le même chemin. Noyau, initrd et exécutable Codex présents. Même wrapper Neovim et mêmes fichiers Git, Bash, Sway, Kitty, Zellij et swaylock que sur le banc. Aucun déploiement sur la machine utilisateur.
- **Profil vierge.** `bash tests/fresh-install.sh` a réussi sur le résultat du banc. Sept serveurs LSP, dix parseurs, définitions et aperçus, renommage multifichier, complétion, formatage, erreurs de syntaxe et correction Ruff. Python système et `.venv` avec debugpy. Compilation des exemples et résolution des points d’arrêt. L’exemple Cargo ne déclare aucun test unitaire. Les vérifications de comportement proviennent des scripts Lua et des exécutions.
- **Débogage et Git.** Le traçage GDB est interdit sur l’hôte. Dans QEMU, `tests/debug.lua` a atteint le point conditionnel en C, C++ et Rust, lu `value == 42`, repris l’exécution et fermé les panneaux. Avertissement de lenteur de GDB en C sous émulation. Dans un pseudo-terminal, édition d’un commit avec Neovim, puis conflit à trois versions résolu avec `git mergetool --no-prompt`. Contenu indexé vérifié et aucun chemin non fusionné.
- **Éditeur.** Tests sur fichiers temporaires du curseur, de l’undo après réouverture et d’EditorConfig. `:checkhealth vim.deprecated` n’a relevé aucune API obsolète. Vérification des arguments Codex par interception, puis processus de test dans un vrai terminal Neovim pour la sélection visuelle, le dossier et la fermeture. Dans la VM, lancement du vrai CLI 0.171.0 depuis un sous-dossier, constat de la racine Git et de `--sandbox read-only`, écran de connexion puis retour au fichier. Aucune authentification, requête au modèle ou validation du contenu d’une réponse.
- **Clavier.** 59 combinaisons Sway et 17 Zellij, sans doublon dans un même mode. Sous Sway, Kitty et Zellij dans QEMU, saisie simulée des quatre directions dans les fenêtres Vim, passage au panneau droit et retour par le préfixe, division du terminal et détachement suivi d’une reprise avec les deux panneaux et le fichier toujours ouvert. Les recherches `rename` et `DiagnosticToggle` ont donné des résultats dans les deux sélecteurs. Sauts F2 dans les deux sens, détail avec Ctrl+p, aperçu Alt+f, invite de renommage Shift+F6, deux références avec Alt+F7. Alt+Entrée a interrogé le serveur sur une position sans action disponible. Menu masqué après désactivation, déclenché par Alt+/ puis automatique après réactivation.
- **Bureau.** Dans la VM, résumé Macchina au premier shell, invite seule au suivant. Copie par `yy`, sélection visuelle, registre explicite, registre nommé et collage par `p`. Aller-retour avec une zone de texte Firefox locale, copie et collage Kitty avec sélection par pointeur virtuel, copie dans l’historique Zellij puis lecture avec `wl-paste`. Service awww actif, fond Mars Express, verrouillage clavier et déverrouillage. Captures identiques avant et pendant la frappe sur le verrou. Écart moyen bureau/verrou de 0,57 sur 255. Le délai et la préparation à la veille ont été vérifiés dans la configuration construite. Les essais chronométrés et le gel simulé restent ceux du 12 décembre.
- **Analyse statique.** L’analyse syntaxique des dix fichiers Nix a réussi. Deadnix, Luacheck sur neuf fichiers, ShellCheck sur les tests, le placement de Firefox et le script Bash substitué avec `-x`, syntaxe shell, TOML, KDL et `git diff --check` ont réussi. Statix signale six `repeated_keys`. Les vérifications globales nixfmt et StyLua retournent encore des écarts sur sept fichiers Nix et six fichiers Lua. Les deux nouveaux modules Lua et `init.lua` respectent ce contrôle. Aucun reformatage général.

**À confirmer sur matériel.** Transmission de Super, Alt et Fn par VirtualBox et le firmware, rendu et contraste réels, batterie et GPU, reprise après veille physique, disposition après un vrai redémarrage, raccourcis de Vimium sur les sites utilisés et séance Codex authentifiée sur un projet partageable. Sous forte charge, la VM a parfois signalé `E1568` lors de la détection de couleur du terminal. Ce délai n’a pas été reproduit en mode headless. Les [contrôles interactifs](verification.md#contrôles-dans-la-session-graphique) séparent ces vérifications des tests automatisés.
