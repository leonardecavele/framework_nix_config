# Framework NixOS

Poste de développement de Léona sur NixOS 26.11. Connexion sur TTY, Sway, Kitty et Zellij, puis Neovim pour le C, le C++, Python, Rust, Go et le développement web. Le terminal occupe tout l'écran au démarrage. Sur le bureau initial, ouvrir Firefox partage l'écran avec le terminal. Fermer Firefox rend la place à Kitty.

| Pour… | Ouvrir |
|---|---|
| Installer directement depuis l’ISO sur un disque déjà préparé | [Installation neuve](docs/migration.md#installation-neuve) |
| Mettre à jour un poste utilisant l’ancien nom | [Renommage et retour en arrière](docs/migration.md#renommage-du-poste) |
| Migrer la VM Plasma existante et revenir en arrière | Les étapes ci-dessous |
| Modifier le poste, consulter les valeurs actives ou préparer une génération | [Framework Config](docs/settings.md) |
| Préparer une mise à jour sans interrompre la session | [Framework Update](docs/settings.md#framework-update) |
| Apprendre les touches, du bureau à l'éditeur | [Raccourcis](docs/shortcuts.md) |
| Écouter sa bibliothèque Navidrome | [Feishin](#musique-avec-feishin) |
| Piloter la session, ouvrir des projets et gérer les fichiers | [Prise en main](docs/daily.md) |
| Connecter le NAS, sauvegarder et restaurer | [Sauvegardes SMB](docs/backups.md) |
| Choisir un éditeur, travailler et déboguer | [Développement](docs/development.md) |
| Examiner les essais, les limites et le coût des IDE | [Bilan du 15 décembre](docs/daily-verification.md) |
| Savoir ce qui a été testé et vérifier la VM | [Vérification et dépannage](docs/verification.md) |
| Comprendre les modules et modifier la configuration | [Architecture](docs/architecture.md) |
| Suivre les exigences, les scénarios A à I et les limites matérielles | [Audit de Framework Settings et du poste](docs/framework-settings-audit.md) |
| Comprendre les corrections de fiabilité et leurs limites | [Stabilisation et cohérence des interfaces](docs/ux-stability.md), [première passe](docs/stability.md) et [revue du 29 décembre](docs/review.md) |
| Examiner les défauts, mesures et tests du 14 décembre | [Audit de maintenance](docs/engineering-audit.md) et [historique](docs/audit.md) |
| Préparer le Framework, le dual boot et le NAS | [Migration matérielle](docs/migration.md) |

## Dès la première connexion

[Framework Desktop](docs/desktop.md) · [Essais et limites](docs/desktop-verification.md)

Ouvrir **Framework Settings** avec `Super+i` pour la session, ou taper `framework-settings` pour toutes les pages du [guide quotidien](docs/daily.md). Utiliser `framework-config` pour les préférences reproductibles et `framework-config --read-only` pour les consulter. `F2` ouvre **Save & Apply** et explique l’effet des changements avant confirmation. `F3` propose notamment **Save only**. `F8` construit sans activation. Dans Neovim, `:Settings` ouvre les préférences et `:Settings keybindings` ses raccourcis. Pour consulter sans modifier, utiliser `:Settings!` ou `:Settings! keybindings`. Le [guide](docs/settings.md) décrit le déploiement, la publication Git et le secours depuis un TTY. Les exemples ci-dessous utilisent les valeurs par défaut.

Le système fournit GCC, Clang, Make, CMake, Bear, pkg-config, Python, Go, Node.js et la chaîne Rust complète. Neovim charge les extensions, les parseurs, les serveurs de langage et les adaptateurs de débogage depuis le store Nix. Ouvrir un fichier avec `nvim` suffit. Aucun gestionnaire de plugins, téléchargement de compilateur ou paquet Python global à installer.

Neovim reste l’éditeur initial. La configuration complète installe aussi PyCharm, GoLand, RustRover et WebStorm avec IdeaVim. Prévoir plusieurs gigaoctets et les licences adaptées. CLion reste désactivé sur cette publication pour raisons de sécurité. Avant une construction légère, utiliser **Editors** ou les [préférences du clone](docs/settings.md#choisir-les-ide-avant-une-première-installation).

Le premier shell de la session de travail affiche un résumé Macchina. Dans un dépôt, l’invite ressemble à `0 leona@framework project (main) $ `. Utiliser `bat fichier` pour lire du code en couleur, `cat` pour la sortie ordinaire et `nvim` pour éditer. Aucun alias `vim` n’est créé.

Ouvrir le menu avec `Super+d` et les tâches avec `Super+Maj+d`. Survoler une application ouverte pour choisir une fenêtre ou son groupe pavé. Le clic droit permet de l’épingler. `Super+Maj+Espace` bascule entre pavage et flottant. Utiliser `Super+p` pour ouvrir un projet, `Super+t` pour retrouver le terminal flottant et `Super+Maj+v` pour le presse-papiers. Depuis le shell du projet, lancer `nvim .`. `Alt+1` ouvre l’arbre, `Alt+6` les problèmes, `Alt+7` la structure et `Alt+9` Lazygit. `Espace oz` masque les outils. Voir le [guide des projets, tests et configurations de lancement](docs/development.md#travailler-dans-un-projet) et les [raccourcis](docs/shortcuts.md#panneaux-et-fichiers).

Dans Neovim, `Espace ?` cherche un raccourci et `Espace fa` une commande. [Codex](docs/development.md#codex-dans-neovim) est installé avec le système. Seule son utilisation nécessite une authentification personnelle.

Depuis la racine du dépôt, ces commandes permettent de vérifier Rust sans accès au registre Cargo. Le programme affiche `42`. Dans Neovim, placer le curseur sur `println!` puis taper `gd` pour ouvrir les sources de la bibliothèque standard.

```bash
cd examples/rust
cargo run --frozen
nvim src/main.rs
```

| Moment | Ce qui reste à faire |
|---|---|
| Installation | Vérifier le matériel et les montages, sélectionner la publication Nixpkgs et définir le mot de passe de `leona` sur une machine neuve. La construction récupère les paquets, le fichier signé de Vimium et le fond Mars Express. |
| Première session | Se connecter sur TTY1. Les réglages du terminal se mettent en place automatiquement. Renseigner ses accès Wi-Fi, son identité Git et ses clés uniquement selon les besoins. |
| Par projet | Ouvrir le `nix-shell` pour les bibliothèques natives spécifiques, préparer les dépendances éventuelles, compiler les cibles natives avant débogage. Les exemples fonctionnent aussi directement dans le shell système. |

Pour vérifier l’ensemble sans utiliser les caches du compte, lancer `bash tests/fresh-install.sh` depuis la racine du dépôt. [Détail des contrôles](docs/verification.md)

## Musique avec Feishin

`Super+m` ouvre Feishin ou ramène sa fenêtre au premier plan. Le lecteur ne démarre pas à la connexion. Les touches lecture/pause, précédent et suivant contrôlent uniquement Feishin, même quand Firefox est actif.

Au premier lancement, fermer les notes de version et garder **Navidrome**, déjà sélectionné. Saisir le nom, l’adresse complète du serveur et les identifiants dans Feishin. Cocher **Save Password** pour permettre la reconnexion après expiration de la session. Feishin chiffre alors le mot de passe avec une clé protégée par le trousseau de connexion via libsecret. L’adresse et les jetons restent dans le profil privé `~/.config/feishin`, hors du dépôt et du store Nix. Ne pas partager ce dossier.

Les nouveaux profils utilisent **Default Light**. Un profil existant conserve ses choix. Pour changer le thème, ouvrir **Settings → General → Theme**. Le paquet Nixpkgs est reconstruit avec cette valeur initiale, car `FS_GENERAL_THEME` ne s’applique qu’au client web de cette version. [Vérifier la lecture et les touches](docs/verification.md#feishin-et-pipewire)

Si le compteur avance sans son, mettre la lecture en pause et essayer **Settings → Playback → Audio player → MPV**. Le paquet Feishin inclut déjà MPV. Ce moteur a permis de mesurer le signal d’un flux Navidrome sur la sortie virtuelle PipeWire.

## Migrer la VM VirtualBox existante

La VM de référence utilise UEFI, 4 vCPU, 16 Gio et un disque virtuel de 100 Gio. Conserver son installation, son compte `leona`, son mot de passe, son fichier matériel et ses partitions. Avant de commencer, prendre un instantané de la VM arrêtée depuis VirtualBox. Redémarrer sous Plasma.

### Récupérer le dépôt dans ton dossier personnel

Depuis le clone GitHub existant, comme `leona` :

```bash
cd ~/framework_nix_config
git status --short --branch
git remote -v
git pull --ff-only origin main
```

`cd` sélectionne le dépôt (adapter le chemin au nom de ton dossier). `status` affiche la branche et les modifications locales. `remote -v` doit indiquer `leonardecavele/framework_nix_config`. `--ff-only` arrête la mise à jour si les historiques divergent. Si ton dossier vient de l'ancienne archive, si tu as des changements à conserver, ou si Git refuse l'avance rapide, laisse le dossier en place et utilise un clone neuf dans ton home :

```bash
git clone git@github.com:leonardecavele/framework_nix_config.git ~/framework_nix_config-sway
cd ~/framework_nix_config-sway
```

Cette adresse utilise la clé SSH déjà autorisée sur ton compte GitHub. Avec une authentification HTTPS existante, l'adresse du dépôt est aussi utilisable en HTTPS.

### Vérifier le matériel et conserver la génération KDE

```bash
ls -l /etc/nixos/hardware-configuration.nix
if [ ! -e hardware-configuration.nix ] && [ ! -L hardware-configuration.nix ]; then
  ln -s /etc/nixos/hardware-configuration.nix hardware-configuration.nix
fi
readlink -f hardware-configuration.nix
test -r hardware-configuration.nix && echo "Fichier matériel lisible"
findmnt /boot
sudo nix-env --list-generations --profile /nix/var/nix/profiles/system
readlink -f /run/current-system
```

`ln -s` relie le dépôt au fichier généré sur cette VM. Si le test n'affiche rien, résoudre le chemin du fichier matériel avant de construire. `findmnt` permet de vérifier où est montée l'ESP. Si la VM utilise `/boot/efi`, conserver la valeur existante de `boot.loader.efi.efiSysMountPoint`. Conserver aussi les éventuelles options de chiffrement, de montage ou d'invité propres à l'installation. Noter le numéro de la génération KDE et le chemin affiché par `readlink`.

Pour garder sa fermeture Nix en plus du profil système, exécuter une fois sous KDE :

```bash
sudo ln -s "$(readlink -f /run/current-system)" /nix/var/nix/gcroots/framework-kde-before-sway
```

Ce lien protège l'ancien système de la collecte. S'il existe déjà, vérifier sa cible avec `readlink -f /nix/var/nix/gcroots/framework-kde-before-sway`. L'entrée GRUB dépend aussi de la présence de la génération dans le profil système. Garder les anciennes générations pendant la migration.

### Fond Mars Express et écran de verrouillage

Nix récupère le [photogramme de Mars Express publié par Polygon](https://www.polygon.com/24147524/mars-express-movie-review-sci-fi-french-animation/) (2360 × 1336) pendant la construction et vérifie son SHA-256 dans `modules/session.nix`. Le bureau et le verrouillage utilisent la même image du store, accessible via `/etc/wallpapers/mars-express.jpg`. La session fonctionne hors ligne. Une ancienne copie dans `assets/wallpapers` est ignorée.

À l'ouverture de Sway, `wallpaper.service` attend que le démon [awww](https://codeberg.org/LGFae/awww) soit prêt puis applique le fond sans transition. La cible Sway lance aussi `swayidle.service`. Le verrou actif a sa propre unité `swaylock.service`, ce qui lui permet de rester en place si le processus de surveillance redémarre. Sway lance Soteria dans la session de connexion pour les demandes Polkit. Après une mise à jour à chaud, enregistrer son travail et fermer puis rouvrir la session pour remplacer les anciens processus.

`Super+Échap`, dix minutes d'inactivité ou la mise en veille déclenchent le même verrouillage. Seule l'image reste visible, même pendant la saisie ou après une erreur. **Taper le mot de passe puis appuyer sur Entrée** pour déverrouiller. [Vérifier le fond et le verrouillage](docs/verification.md#fond-et-verrouillage)

### Construire et programmer le prochain démarrage

Les commandes avec `-I` supposent que le clone et son lien matériel contiennent tous les réglages nécessaires. **Si la machine a des options locales dans `/etc/nixos/configuration.nix`**, notamment une ESP sur `/boot/efi`, [conserver ce point d’entrée](#utiliser-ce-clone-pour-les-futures-reconstructions) et omettre `-I nixos-config=…` pour `build` et `boot`. Avant `boot`, vérifier que `cat result/etc/framework/esp` indique le montage EFI réel et que `cat result/etc/framework/repository` désigne le clone attendu.

```bash
sudo nix-channel --add "$(cat nixpkgs-channel)" nixos
sudo nix-channel --update nixos
sudo nixos-rebuild build -I nixos-config="$PWD/configuration.nix"
```

Le premier appel fixe le canal de root à la publication inscrite dans le dépôt. Le deuxième récupère cette publication. `-I nixos-config=…` désigne exactement le point d'entrée de ce clone. `build` produit le système dans `./result` pendant que Plasma continue de tourner. En cas d'erreur, rester sur KDE et lire la première dérivation ou option en échec.

Comparer `cat result/nixos-version` au suffixe de l’URL dans `nixpkgs-channel`. Le module de maintenance signale une publication différente pendant l’évaluation. Vérifier également `nix-instantiate --eval -E '(import <nixpkgs> {}).lib.version'` sans sudo dans le terminal qui lance les shells de projet. Un canal personnel ou `NIX_PATH` peut les orienter vers une autre version. L’avertissement ne modifie aucun canal.

Après un build réussi, `bash tests/fresh-install.sh ./result` teste le nouveau profil depuis le clone, sans activer la génération. Après avoir enregistré les fichiers ouverts, programmer le prochain démarrage depuis le même dossier.

```bash
sudo nixos-rebuild boot -I nixos-config="$PWD/configuration.nix" &&
sudo systemctl reboot
```

`boot` prépare la nouvelle génération pour GRUB. `&&` conditionne le redémarrage à sa réussite. Au démarrage, entrer `leona` et le mot de passe existant sur TTY1 avec le clavier **US**. Sway lance Kitty et rattache la session Zellij `dev`. `Super+b` ouvre Firefox. `Super+Shift+e` puis `Entrée` ferme la session automatique et rend la main à l’écran de connexion de TTY1. Pour un shell de secours, utiliser `Ctrl+Alt+F2`.

### Utiliser ce clone pour les futures reconstructions

Pour qu'un simple `sudo nixos-rebuild build` retrouve aussi le clone, lancer `realpath configuration.nix` dans le dépôt et `readlink -f /etc/nixos/configuration.nix`. S'ils désignent déjà le même fichier, la configuration par défaut est prête. Si le second est un lien vers un autre dépôt, garder le lien en place et utiliser `-I` jusqu'au choix délibéré d'un nouveau point d'entrée.

Si `/etc/nixos/configuration.nix` est un fichier ordinaire, en faire une sauvegarde et l'ouvrir dans Neovim :

```bash
sudo cp -n /etc/nixos/configuration.nix /etc/nixos/configuration.before-sway.nix
SUDO_EDITOR=nvim sudoedit /etc/nixos/configuration.nix
```

`cp -n` préserve une sauvegarde déjà présente. Dans Vim, utiliser la valeur exacte fournie par `realpath` dans l'import suivant. Préserver les éventuels réglages matériels locaux indispensables dans ce point d'entrée. Enregistrer avec `:wq`.

```nix
{
  imports = [ /home/leona/framework_nix_config/configuration.nix ];
}
```

Vérifier ensuite depuis le même dossier :

```bash
sudo nixos-rebuild build
readlink -f result
```

Le chemin du résultat doit être identique à celui du build explicite si les imports et le canal sont identiques. Chaque reconstruction avec sudo applique du code modifiable par le propriétaire du clone. Garder celui-ci sous le compte administrateur `leona`.

## Si le premier démarrage échoue

- **Écran noir ou application bloquée.** `Ctrl+Alt+F2` ouvre la console de secours. VirtualBox peut envoyer cette combinaison via son menu de saisie clavier. Se connecter puis consulter `journalctl -b -p warning` (avertissements du démarrage) et `journalctl --user -b` (services de la session). TTY2 se comporte comme un shell ordinaire. `Ctrl+Alt+F1` revient à TTY1.
- **Revenir immédiatement à KDE.** Redémarrer, choisir la génération KDE relevée dans les anciennes configurations du menu GRUB. Les données du home sont partagées entre générations. Depuis ce démarrage, `sudo nixos-rebuild boot --rollback` programme la génération précédente si KDE précède directement la génération Sway dans le profil. S'il y a eu d'autres essais, utiliser le numéro vérifié avec `sudo nix-env --profile /nix/var/nix/profiles/system --switch-generation NUMERO`, puis `sudo /nix/var/nix/profiles/system/bin/switch-to-configuration boot`. Recontrôler le menu au prochain démarrage.
- **Réessayer.** Depuis KDE ou TTY2, corriger la configuration Git puis refaire `build` et `boot`. Un retour de génération restaure les logiciels système. Le dépôt, le profil Firefox, les projets et les autres fichiers personnels gardent leurs propres versions.

## Organisation et entretien

| Chemin | Ce qu'on y change |
|---|---|
| `settings/`, `modules/settings.nix`, `tools/framework-settings/` | Préférences, catalogue, génération des configurations et interface |
| `configuration.nix`, `modules/boot.nix` | Identité, clavier, imports, GRUB EFI |
| `modules/desktop.nix`, `config/sway/` | Sway, audio, Feishin, Firefox, polkit et raccourcis |
| `modules/session.nix`, `config/swaylock/` | Fond, sorties vidéo et verrouillage |
| `modules/config-files.nix` | Déploiement des fichiers XDG et liens du compte |
| `modules/terminal.nix`, `config/{kitty,zellij,bash,macchina,…}/` | Terminal, panneaux et outils en ligne de commande |
| `modules/backup.nix`, `modules/hardware.nix`, `modules/media.nix` | Copies vers le NAS, alimentation, profils d’écran, presse-papiers et capture |
| `modules/editors.nix` | Sélection des IDE JetBrains et IdeaVim |
| `modules/editor.nix`, `config/nvim/lua/framework/` | Plugins empaquetés par Nix et comportement de l'éditeur |
| `modules/development.nix`, `examples/`, `tests/` | Git, compilateurs, dépendances par projet et tests exécutables |
| `modules/maintenance.nix`, `nixpkgs-channel` | Collecte hebdomadaire, déduplication et révision Nixpkgs |

Les fichiers natifs vivent dans le dépôt. À la connexion, les chemins manquants de Kitty, Zellij, Macchina, swaylock, Wofi, Mako, Yazi, btop et Lazygit sont reliés individuellement à `/etc/framework`. Les [anciens liens gérés](docs/migration.md#renommage-du-poste) sont mis à jour automatiquement. Les fichiers personnels et les autres liens sont conservés. Une cible différente est signalée à la connexion, y compris si le lien est cassé. Examiner par exemple `ls -l ~/.config/kitty/kitty.conf` avant de décider de déplacer sa copie. La session automatique de TTY1 lit explicitement `/etc/sway/config` pour garantir le lancement du verrouillage. Une session lancée manuellement avec `sway` peut encore utiliser le profil personnel. L'éditeur Nix charge sa configuration Lua via le wrapper Neovim. Sauvegarder tout ancien init ou plugin personnel avant de choisir de le réutiliser.

Modifier les sources avec Neovim, examiner `git diff`, puis reconstruire. Le nouveau profil est actif au prochain démarrage après `boot`. La page **Terminal** règle la taille et l’opacité de Kitty. Les réglages de la page **Neovim** s’appliquent à l’ouverture suivante de l’éditeur sur la nouvelle génération. Kitty utilise Cascadia Mono et une opacité de 0,92 sur le blanc et le fond par défaut. Neovim utilise Catppuccin Latte avec un fond transparent. Les fenêtres flottantes restent opaques pour être lisibles. Un site, un PDF ou une TUI qui impose son propre fond peut recouvrir l'image.

Par défaut, la collecte hebdomadaire libère les chemins sans racine. Le menu GRUB présente au maximum huit générations. Cette limite ne supprime aucune génération du profil. La [politique de conservation](docs/settings.md#maintenance-et-retour-arrière) est indépendante et désactivée par défaut. Surveiller la place avec `df -h /nix /boot` et la liste des générations avec `sudo nix-env --list-generations --profile /nix/var/nix/profiles/system`. `systemctl list-timers nix-gc.timer` affiche la prochaine collecte. [Framework Update](docs/settings.md#framework-update) prépare les mises à jour de la série stable sur secteur. Ouvrir **Config → Updates** pour consulter les contrôles et, après accord, choisir la génération du prochain démarrage. Aucun redémarrage automatique. La préparation hebdomadaire se désactive dans **Maintenance**. Pour un changement de série, lire les notes de version et tester dans la VM. Garder `system.stateVersion = "26.11"`.

Les profils Firefox, l’historique Bash, les sessions Zellij, l’historique de modifications Neovim, les images locales, les clés, les venv, les caches Cargo et les données Docker restent hors de Git. La publication Nixpkgs fixe les versions des outils système, y compris Rust. Les dépendances des projets suivent leurs propres fichiers de verrouillage. [Publication Nixpkgs utilisée](https://releases.nixos.org/nixos/26.11/nixos-26.11.2320.ff8c1669a92f/)
