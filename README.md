# nixos-config

Poste de développement pour 42. Cette première version cible une VM NixOS 26.11 « Zokor », x86-64, démarrée en UEFI. Elle installe Plasma en anglais, Firefox, Discord, les outils de développement et GRUB. Windows, le thème Minecraft et le NAS interviennent après la validation de la VM.

## Point de départ

| Fichier | Rôle |
|---|---|
| `configuration.nix` | Imports explicites, compte `leona`, réseau, langue et Vim |
| `hardware-configuration.nix` | Fichier local fourni par l'installateur, ignoré par Git |
| `modules/boot.nix` | GRUB UEFI et menu de huit générations au maximum |
| `modules/desktop.nix` | Plasma 6, écran de connexion, audio, Firefox et Discord |
| `modules/development.nix` | Compilateurs, Rustup, IDE et Docker avec Compose |
| `modules/maintenance.nix` | Collecte hebdomadaire et déduplication du store |
| `nixpkgs-channel` | Adresse immuable de la publication Nixpkgs testée |
| `examples/` | Trois environnements de projet indépendants |
| [Développement](docs/development.md) | Première compilation, versions de Rust et réglages des IDE |
| [Migration](docs/migration.md) | Inventaire du Framework, UEFI, NTFS, récupération et NAS |
| [Vérification](docs/verification.md) | Résultats obtenus et recette à faire dans la VM |

Le dépôt contient une branche `main`. Les fichiers matériel, mots de passe et clés privées restent hors historique. Le point d'entrée requiert le vrai fichier matériel dès la première évaluation sur la machine.

## Installer la VM sur Windows

- Dans VirtualBox, créer une VM Linux 64 bits, activer EFI, désactiver Secure Boot pour cette VM et choisir le réseau NAT. Utiliser uniquement un nouveau disque virtuel dynamique. Comme point de départ pour Plasma et les IDE, prévoir 4 vCPU, 8 Gio de RAM et 100 Gio de disque virtuel. Avec 32 Gio sur l'hôte, 12 Gio pour la VM donnent plus de marge à l'indexation. La place réellement libre sur l'hôte compte aussi.
- Monter l'ISO graphique Intel/AMD de la stable **26.11**, vérifier sa somme SHA-256 avec celle de la même publication. Dans PowerShell, `Get-FileHash -Algorithm SHA256` suivi du chemin de l'ISO calcule la somme. [Téléchargement officiel](https://nixos.org/download/)
- Démarrer l'installateur graphique dans la VM. Choisir English, le clavier réel (le dépôt suppose un AZERTY français), Plasma, et le login **leona**. Définir un mot de passe dans l'installateur. Vérifier que la liste des disques contient uniquement le disque virtuel neuf avant d'accepter le plan de l'installateur. Laisser celui-ci produire la configuration matérielle. Démarrer ensuite depuis le disque virtuel, ISO éjectée.
- Ouvrir Konsole. Exécuter les contrôles suivants dans la VM. La version doit commencer par 26.11, le compte doit être `leona`, le test UEFI doit afficher `UEFI`, et l'ESP doit être une partition FAT montée. Vérifier aussi que le fichier matériel existe. L'installeur conserve le mot de passe de ce compte pendant la reconstruction.

```bash
nixos-version
whoami
test -d /sys/firmware/efi && echo UEFI
lsblk -o NAME,SIZE,FSTYPE,PARTTYPENAME,MOUNTPOINTS
ls -l /etc/nixos/hardware-configuration.nix
```

`lsblk -o` choisit les colonnes affichées. Si l'ESP est montée sur `/boot/efi`, ajouter `efi.efiSysMountPoint = "/boot/efi";` dans le bloc `boot.loader` du module boot avant le premier build. La valeur native par défaut est `/boot`. Si l'installateur a produit un réglage indispensable dans son `configuration.nix` (par exemple le déverrouillage d'un disque chiffré), le conserver dans la configuration locale avant toute activation. Pour ce premier essai, un disque virtuel standard non chiffré simplifie le test.

## Appliquer le dépôt dans la VM

Mettre l'archive dans `~/Downloads/nixos-config.zip`. Les commandes ci-dessous supposent une VM fraîche et un dossier `/etc/nixos/nixos-config` encore absent. Prendre un instantané de la VM arrêtée depuis VirtualBox avant la première activation, puis la relancer. L'archive contient le dépôt Git, y compris les commits.

```bash
nix-shell -p git vim unzip
sudo "$(command -v unzip)" -q "$HOME/Downloads/nixos-config.zip" -d /etc/nixos
cd /etc/nixos/nixos-config
sudo ln -s ../hardware-configuration.nix hardware-configuration.nix
sudo cp -n /etc/nixos/configuration.nix /etc/nixos/configuration.installer.nix
sudo "$(command -v vim)" /etc/nixos/configuration.nix
```

`nix-shell -p` ouvre un shell temporaire avec les trois outils. `command -v` donne leurs chemins même si le PATH de sudo diffère. `unzip -q … -d` extrait dans le dossier indiqué. `ln -s` relie le dépôt au fichier matériel de cette VM. `cp -n` garde la configuration originale sans écraser une sauvegarde existante. Dans Vim, remplacer le contenu de **/etc/nixos/configuration.nix** par le fichier complet ci-dessous, enregistrer avec `:wq`. Le reste du dépôt, sous `/etc/nixos/nixos-config`, appartient à root. Ainsi les commandes habituelles de reconstruction reprennent toujours le dépôt.

```nix
{
  imports = [ ./nixos-config/configuration.nix ];
}
```

Depuis `/etc/nixos/nixos-config`, fixer le canal de root à la publication testée, puis construire et essayer le système.

```bash
sudo nix-channel --add "$(cat nixpkgs-channel)" nixos
sudo nix-channel --update nixos
sudo nix-instantiate --find-file nixpkgs
sudo nixos-rebuild build
sudo nixos-rebuild test
```

`--add` associe l'adresse du fichier au nom `nixos`. `--update nixos` installe cette révision. `--find-file` montre les sources résolues par Nix. `build` produit le système sans l'activer. `test` l'active pour la session en cours et peut redémarrer l'interface graphique. Sauvegarder son travail avant ce test. Vérifier la connexion, la langue, Konsole, le réseau et sudo. Pour enregistrer la génération et installer GRUB sur **le disque virtuel**, après le contrôle de l'ESP ci-dessus, utiliser la commande suivante.

```bash
sudo nixos-rebuild switch
```

Redémarrer depuis le menu Plasma et vérifier que GRUB puis Plasma s'affichent. Faire ensuite les essais de [développement](docs/development.md). Si l'UEFI de la VM démarre encore l'ancien chargeur, sélectionner l'entrée NixOS/GRUB dans le menu du firmware virtuel. L'option `device = "nodev"` utilise l'installation EFI de GRUB sans écrire de MBR. L'installateur et le dépôt doivent démarrer dans le même mode UEFI.

## Choix du bureau et du réseau

| Choix | Conséquence pratique |
|---|---|
| Plasma 6 et Plasma Login Manager | Bureau complet, réglages d'écrans et du portable intégrés, session Wayland. XWayland assure la compatibilité des applications X11. La configuration ne dépend pas d'une session Plasma X11. |
| GNOME | Autre bureau Wayland complet. L'organisation de Plasma convient ici pour les fenêtres JetBrains, la barre des tâches et les réglages multi-écrans sans extensions. |
| Xfce | Option plus légère pour une petite VM. Les écrans de densités différentes et l'intégration Wayland ont davantage de poids sur le portable final. |
| Audio et énergie | PipeWire gère l'audio, dont les clients PulseAudio. Plasma active déjà power-profiles-daemon et fwupd sur cette révision. Aucun second gestionnaire d'énergie à régler. |
| Applications | Console, gestionnaire de fichiers et outils de bureau usuels de KDE. Le module écarte Elisa, Kate, Discover et KRDP ainsi que la suite d'information personnelle KDE. |

Le compte normal utilise `wheel` pour sudo et `networkmanager` pour les connexions. Pare-feu actif, aucun serveur SSH ni port entrant ajouté par le projet. Pour Git en SSH, garder la clé privée dans `~/.ssh`, avec une phrase secrète et des droits réservés au compte. Pour un conteneur de développement local, publier sur `127.0.0.1` si seul le portable doit y accéder. Docker crée ses propres règles réseau. Le groupe `docker` donne des privilèges équivalents à root, d'où l'usage de sudo. [Documentation Docker](https://docs.docker.com/engine/install/linux-postinstall/)

## Mettre à jour et revenir en arrière

Toutes les une à deux semaines et lors d'une alerte importante, vérifier la publication de la branche stable. Le canal du dépôt est figé. Un simple `--update` sur son adresse immuable récupère la même révision. Pour obtenir une nouvelle publication, depuis le dépôt dans la VM, exécuter d'abord cette lecture distante.

```bash
curl -fsSL -o /dev/null -w '%{url_effective}\n' https://channels.nixos.org/nixos-26.11/git-revision
```

`-f` signale un échec HTTP, `-sS` garde les erreurs, `-L` suit la redirection et `-w` affiche l'adresse finale. Copier l'URL de publication jusqu'au dossier de version inclus, **sans** `/git-revision`, dans `nixpkgs-channel` avec `sudo vim nixpkgs-channel`. Vérifier le domaine `releases.nixos.org` et la branche `26.11`. Refaire `--add`, `--update`, `build`, `test` et `switch` ci-dessus, puis redémarrer. Après validation, `sudo git add nixpkgs-channel` prépare la modification et `sudo git commit -m "Update stable Nixpkgs snapshot"` l'enregistre. Au premier commit personnel, configurer le nom et le courriel Git locaux voulus avec `sudo git config user.name` et `sudo git config user.email` suivis de leurs valeurs.

- **Récupération.** Après un simple `test`, redémarrer retrouve la génération de démarrage précédente. Après un `switch`, sélectionner une génération connue dans GRUB. Depuis un système fonctionnel, `sudo nixos-rebuild switch --rollback` réactive la génération précédente du profil système. Si plusieurs versions sont intervenues, vérifier laquelle avec `sudo nixos-rebuild list-generations`. Corriger ou annuler le commit fautif, remettre le canal de cette révision avec les deux commandes `nix-channel`, puis reconstruire. Un rollback système conserve les fichiers personnels, le canal et le dépôt dans leur état courant.
- **Rythme.** La machine applique les mises à jour lors de ces reconstructions manuelles. Cela laisse tester le noyau, Plasma et les IDE ensemble. Les correctifs de sécurité dépendent donc du respect de cette cadence. Pour changer de version stable, lire les notes de migration, choisir une nouvelle publication, prendre un instantané ou une sauvegarde, puis suivre la même séquence.
- **Compatibilité.** `system.stateVersion = "26.11"` enregistre les valeurs de compatibilité de l'installation initiale, notamment pour certains formats de données et services. Garder cette valeur aux mises à jour, sauf migration explicitement documentée. Garder la valeur d'origine si l'on adapte le dépôt à une installation préexistante plus ancienne.
- **Espace.** `df -h / /boot` affiche l'espace restant. `sudo nixos-rebuild list-generations` liste les générations. Le menu GRUB en affiche jusqu'à huit. La collecte hebdomadaire récupère les objets sans référence et garde tous les profils encore référencés. `auto-optimise-store` mutualise les fichiers identiques. Les fichiers personnels et les volumes Docker ont un cycle de vie distinct.
- **Rétention.** Quand l'espace se réduit, identifier d'abord une génération testée. L'option `--delete-generations +8` de `nix-env`, appliquée explicitement au profil `/nix/var/nix/profiles/system`, permet de conserver les huit générations récentes dans le cas habituel où la plus récente est active. Vérifier que la génération de secours en fait partie avant tout retrait. La collecte suivante libère les objets devenus inutilisés. Un `sudo nixos-rebuild boot` régénère le menu pour le prochain démarrage.
- **Reproductibilité.** Une copie Git seule ne fixe pas un canal mobile. Conserver ensemble la publication immuable, le commit du dépôt et le vrai fichier matériel. Les exemples utilisent le même `<nixpkgs>` si aucun canal personnel ne le masque. Vérifier sa révision avec `cat "$(nix-instantiate --find-file nixpkgs)/.git-revision"`. Les caches des IDE, leurs extensions, les installations Rustup, les paquets pip et le contenu du NAS suivent leurs propres versions.

[Manuel officiel NixOS](https://nixos.org/manual/nixos/stable/) · [Annonce de la 26.11](https://nixos.org/blog/announcements/2026/nixos-2611/) · [Sources exactes](https://github.com/NixOS/nixpkgs/tree/c8885d2a398f53541d10ffc942829889bb43c941)
