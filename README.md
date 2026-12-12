# Framework NixOS

Poste de développement de Léona sur NixOS 26.11. Connexion sur TTY, Sway, Kitty et Zellij, puis Neovim pour le C, le C++, Python et Rust. Le terminal occupe tout l'écran au démarrage. Sur le bureau initial, ouvrir Firefox partage l'écran avec le terminal. Fermer Firefox rend la place à Kitty.

| Pour… | Ouvrir |
|---|---|
| Installer directement depuis l’ISO sur un disque déjà préparé | [Installation neuve](docs/migration.md#installation-neuve) |
| Migrer la VM Plasma existante et revenir en arrière | Les étapes ci-dessous |
| Apprendre les touches, du bureau à l'éditeur | [Raccourcis](docs/shortcuts.md) |
| Passer de JetBrains à Neovim, travailler et déboguer | [Développement](docs/development.md) |
| Savoir ce qui a été testé et vérifier la VM | [Vérification et dépannage](docs/verification.md) |
| Préparer le Framework, le dual boot et le NAS | [Migration matérielle](docs/migration.md) |

## Dès la première connexion

Le système fournit GCC, Clang, Make, CMake, Bear, pkg-config, Python et la chaîne Rust complète. Neovim charge les extensions, les parseurs, les serveurs de langage et les adaptateurs de débogage depuis le store Nix. Ouvrir un fichier avec `nvim` suffit. Aucun gestionnaire de plugins, téléchargement de compilateur ou paquet Python global à installer.

Depuis la racine du dépôt, ces commandes permettent de vérifier Rust sans accès au registre Cargo. Le programme affiche `42`. Dans Neovim, placer le curseur sur `println!` puis taper `gd` pour ouvrir les sources de la bibliothèque standard.

```bash
cd examples/rust
cargo run --frozen
nvim src/main.rs
```

| Moment | Ce qui reste à faire |
|---|---|
| Installation | Vérifier le matériel et les montages, sélectionner la publication Nixpkgs et définir le mot de passe de `leona` sur une machine neuve. La construction récupère les paquets et le fichier signé de Vimium. |
| Première session | Se connecter sur TTY1. Les réglages du terminal se mettent en place automatiquement. Renseigner ses accès Wi-Fi, son identité Git et ses clés uniquement selon les besoins. Le fond d’écran est facultatif. |
| Par projet | Ouvrir le `nix-shell` pour les bibliothèques natives spécifiques, préparer les dépendances éventuelles, compiler les cibles natives avant débogage. Les exemples fonctionnent aussi directement dans le shell système. |

Pour vérifier l’ensemble sans utiliser les caches du compte, lancer `bash tests/fresh-install.sh` depuis la racine du dépôt. [Détail des contrôles](docs/verification.md)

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
sudo ln -s "$(readlink -f /run/current-system)" /nix/var/nix/gcroots/devbook-kde-before-sway
```

Ce lien protège l'ancien système de la collecte. S'il existe déjà, vérifier sa cible avec `readlink -f /nix/var/nix/gcroots/devbook-kde-before-sway`. L'entrée GRUB dépend aussi de la présence de la génération dans le profil système. Garder les anciennes générations pendant la migration.

### Fond Mars Express, facultatif

Le photogramme provient de la critique de Polygon. L'original de **2360 × 1336** montre le même visage robotique scindé que le visuel 1600 × 900. Le dépôt utilise une copie locale ignorée par Git. Sans elle, Sway utilise un fond gris clair uni. [Article et crédit de l'image](https://www.polygon.com/24147524/mars-express-movie-review-sci-fi-french-animation/)

Depuis la racine du dépôt, ces commandes créent le dossier, téléchargent l'original sous un nom temporaire, vérifient son empreinte et le mettent en place après vérification :

```bash
mkdir -p assets/wallpapers
(
  cd assets/wallpapers || exit 1
  curl -fL 'https://static0.polygonimages.com/wordpress/wp-content/uploads/chorus/uploads/chorus_asset/file/25430839/Mars_Express_04____Everybody_On_Deck___GKIDS.jpg' -o mars-express.download &&
  echo '5b666055a586663c5d3f1b5f1f09364081d0ecf855ed66ac3908357f25578694  mars-express.download' | sha256sum -c - &&
  mv -n mars-express.download mars-express.jpg
)
```

`curl -fL` suit les redirections et échoue sur erreur HTTP. `mv -n` préserve une image personnelle déjà en place. Le service utilisateur `awww`, successeur de `swww`, affiche l'image par recadrage proportionnel, sans transition. Changer ce fichier puis reconstruire pour changer le fond. [Projet awww](https://codeberg.org/LGFae/awww)

### Construire et programmer le prochain démarrage

```bash
sudo nix-channel --add "$(cat nixpkgs-channel)" nixos
sudo nix-channel --update nixos
sudo nixos-rebuild build -I nixos-config="$PWD/configuration.nix"
```

Le premier appel fixe le canal de root à la publication inscrite dans le dépôt. Le deuxième récupère cette publication. `-I nixos-config=…` désigne exactement le point d'entrée de ce clone. `build` produit le système dans `./result` pendant que Plasma continue de tourner. En cas d'erreur, rester sur KDE et lire la première dérivation ou option en échec.

Après un build réussi, `bash tests/fresh-install.sh ./result` teste le nouveau profil depuis le clone, sans activer la génération. Après avoir enregistré les fichiers ouverts, programmer le prochain démarrage depuis le même dossier.

```bash
sudo nixos-rebuild boot -I nixos-config="$PWD/configuration.nix" &&
sudo systemctl reboot
```

`boot` prépare la nouvelle génération pour GRUB. `&&` conditionne le redémarrage à sa réussite. Au démarrage, entrer `leona` et le mot de passe existant sur TTY1 avec le clavier **US**. Sway lance Kitty et rattache la session Zellij `dev`. `Super+b` ouvre Firefox. `Super+Shift+e`, puis `Entrée`, ramène au shell local.

### Utiliser ce clone pour les futures reconstructions

Les commandes explicites ci-dessus fonctionnent dès maintenant. Pour qu'un simple `sudo nixos-rebuild build` retrouve aussi le clone, lancer `realpath configuration.nix` dans le dépôt et `readlink -f /etc/nixos/configuration.nix`. S'ils désignent déjà le même fichier, la configuration par défaut est prête. Si le second est un lien vers un autre dépôt, garder le lien en place et utiliser `-I` jusqu'au choix délibéré d'un nouveau point d'entrée.

Si `/etc/nixos/configuration.nix` est un fichier ordinaire, en faire une sauvegarde et l'ouvrir dans Vim :

```bash
sudo cp -n /etc/nixos/configuration.nix /etc/nixos/configuration.before-sway.nix
sudo vim /etc/nixos/configuration.nix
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
| `configuration.nix`, `modules/boot.nix` | Identité, clavier US, imports, GRUB EFI |
| `modules/desktop.nix`, `config/sway/` | Session, écran, audio, Firefox, polkit et raccourcis du bureau |
| `modules/terminal.nix`, `config/{kitty,zellij,bash,…}/` | Terminal, panneaux et outils en ligne de commande |
| `modules/editor.nix`, `config/nvim/lua/devbook/` | Plugins empaquetés par Nix et comportement de l'éditeur |
| `modules/development.nix`, `examples/`, `tests/` | Compilateurs, dépendances par projet et tests exécutables |
| `modules/maintenance.nix`, `nixpkgs-channel` | Collecte hebdomadaire, déduplication et révision Nixpkgs |

Les fichiers natifs vivent dans le dépôt. À la connexion, les chemins manquants de Kitty, Zellij, Wofi, Mako, Yazi, btop et Lazygit sont reliés individuellement à `/etc/devbook`. Un fichier personnel ou un lien déjà présent garde la priorité. Vérifier par exemple `ls -l ~/.config/kitty/kitty.conf` avant de chercher une différence visuelle. Un ancien `~/.config/sway/config` a également priorité sur `/etc/sway/config`. Pour adopter la version du dépôt, renommer volontairement son fichier en sauvegarde et se reconnecter. L'éditeur Nix charge sa configuration Lua via le wrapper Neovim. Sauvegarder tout ancien init ou plugin personnel avant de choisir de le réutiliser.

Modifier les sources avec Vim, examiner `git diff`, puis reconstruire. Le nouveau profil est actif au prochain démarrage après `boot`. La taille et l'opacité se règlent dans `config/kitty/kitty.conf`, les couleurs de Neovim dans `config/nvim/lua/devbook/init.lua`. Le blanc et le fond terminal par défaut laissent voir l'image. Les fenêtres flottantes restent opaques pour être lisibles. Un site, un PDF ou une TUI qui impose son propre fond peut recouvrir l'image.

La collecte hebdomadaire libère les chemins sans racine. Le menu GRUB présente au maximum huit générations. `systemctl list-timers nix-gc.timer` affiche la prochaine collecte. Les mises à jour sont manuelles. Pour actualiser la stable, choisir une publication officielle immuable, modifier `nixpkgs-channel`, relire le diff, répéter les deux commandes de canal puis `build`, les tests et `boot`. Conserver les liens et générations de secours jusqu'à validation. Pour changer de série NixOS, lire d'abord les notes de version et tester dans la VM. Garder `system.stateVersion = "26.11"`.

Les profils Firefox, l’historique Bash, les sessions Zellij, l’historique de modifications Neovim, les images locales, les clés, les venv, les caches Cargo et les données Docker restent hors de Git. La publication Nixpkgs fixe les versions des outils système, y compris Rust. Les dépendances des projets suivent leurs propres fichiers de verrouillage. [Publication Nixpkgs utilisée](https://releases.nixos.org/nixos/26.11/nixos-26.11.1344.c8885d2a398f/)
