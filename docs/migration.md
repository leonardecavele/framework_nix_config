# De la VM au Framework

## Renommage du poste

Le nom d’hôte passe de `devbook` à `framework`. Le dépôt reste `framework_nix_config`. Depuis le clone à jour, suivre la [procédure de construction](../README.md#construire-et-programmer-le-prochain-démarrage) et tester `bash tests/fresh-install.sh ./result` avant de programmer le prochain démarrage. La construction seule ne modifie aucun lien du compte.

Si `/etc/nixos/configuration.nix` importe encore une copie sous `/etc/nixos/devbook`, conserver cette copie et son lien matériel. Utiliser le [chemin explicite du clone](../README.md#utiliser-ce-clone-pour-les-futures-reconstructions) pour la mise à jour. Ne pas déplacer un dossier encore importé. Une racine de collecte Nix créée sous l’ancien nom continue de protéger sa génération.

À la première connexion de `leona` sur la nouvelle génération, le [script de migration](../migrations/rename-links.bash) reconnaît les liens XDG par leur emplacement et leur cible exacte sous `/etc/devbook`, même si cette cible a disparu. Il les redirige vers `/etc/framework` avant le démarrage de Sway. Macchina utilise `Framework.toml`. Une configuration Macchina personnelle peut garder son ancien nom de thème grâce à un lien. Les fichiers personnels, les liens vers d’autres cibles, les sessions Zellij `dev` et les données des applications restent en place.

Vérifier `hostname` et `readlink "${XDG_CONFIG_HOME:-$HOME/.config}/kitty/kitty.conf"`. Les valeurs attendues sont `framework` et `/etc/framework/kitty/kitty.conf` pour un profil géré. Les éventuels scripts personnels, imports Lua ou entrées réseau utilisant l’ancien nom restent à adapter par leur propriétaire.

**Retour à une génération antérieure au renommage.** Son script de connexion ne connaît pas les nouveaux liens. Après son démarrage, depuis le clone à jour et sous le compte `leona`, lancer `bash migrations/rename-links.bash --rollback` sans sudo. Rouvrir la session. Le script vérifie la présence de l’ancien thème système avant de rétablir les liens. Un prochain démarrage sur la nouvelle génération réappliquera la migration.

## Retrouver les préférences après un transfert

Utiliser un clone personnel sous le compte qui lancera les constructions. Examiner les propriétaires et modes de `configuration.nix`, de `settings/` et de ses trois JSON. Garder de vrais fichiers JSON dans le clone. Les liens XDG gérés dans le répertoire personnel sont distincts et se recréent à la connexion. Copier séparément les dossiers `settings/local/local-…` utilisés, ou rétablir les ressources publiques dans le fichier de préférences avant de construire. Les fonds privés ne voyagent pas avec Git.

Si un profil a été préparé par `boot`, comparer `readlink -f /run/current-system` et `readlink -f /nix/var/nix/profiles/system` avant tout retour arrière. Consulter [la procédure de secours](settings.md#édition-manuelle-et-secours). Une différence entre ces liens ne signifie pas que le système actif a changé.

## Avant de toucher au SSD

Sur le Framework, relever le modèle exact, l'architecture du processeur, le GPU et la version du firmware. Depuis Windows, ouvrir Informations système (`msinfo32`) pour le modèle, le mode BIOS et l'état de Secure Boot. Dans PowerShell administrateur, ces lectures donnent l'inventaire à examiner ensemble avant tout changement.

```powershell
Get-Disk
Get-Partition
Get-Volume
manage-bde -status
```

Elles listent les disques physiques, la table de partitions, les volumes et l'état de BitLocker. Conserver une copie vérifiée des données de production musicale, un support de récupération Windows et, si le chiffrement est actif, la clé de récupération BitLocker accessible depuis un autre appareil. Ne jamais communiquer cette clé ou une clé privée.

Depuis l'ISO NixOS démarrée en UEFI, `lsblk -o NAME,MODEL,SIZE,TYPE,FSTYPE,PARTTYPENAME,UUID,MOUNTPOINTS` affiche taille, type, UUID et montages. `lscpu` identifie le processeur. `lspci -nnk` indique les identifiants PCI et pilotes actifs (si nécessaire, `nix-shell -p pciutils` fournit l'outil). `test -d /sys/firmware/efi && echo UEFI` confirme le mode de démarrage. Comparer les relevés Windows/Linux, l'espace libre de l'ESP et les sauvegardes **avant de décider du partitionnement**. Aucun nom de périphérique n'est prédéfini dans ce guide.

## Répartition à valider

| Affectation | Objectif décimal | Ordre de grandeur binaire |
|---|---:|---:|
| SSD entier | 4 To | 3,64 Tio |
| Windows musique | environ 3,5 To, moins la place des partitions système | environ 3,18 Tio avant ajustement |
| Racine Linux | 400 Go | environ 373 Gio |
| Échange NTFS | 100 Go | environ 93 Gio |

EFI, MSR et récupération Windows consomment aussi de la place. Si Windows est déjà installé, examiner avec Gestion des disques la réduction possible de son volume. Si le SSD est encore vierge, installer d'abord Windows en mode UEFI, en laissant l'espace prévu pour Linux et le partage. Pour ces deux scénarios, arrêter la préparation au stade de l'inventaire jusqu'à validation du plan réel.

**Chiffrement.** LUKS2 pour la racine protège les sources, clés et sessions en cas de perte du portable. Choisir la stratégie de déverrouillage et de récupération avant la création du volume, puis vérifier que GRUB peut lire les éléments nécessaires au démarrage. Un `/boot` distinct et lisible peut être approprié. Conserver les réglages `boot.initrd.luks` générés. Quand BitLocker protège Windows, prévoir sa suspension temporaire selon Microsoft avant les changements de chaîne de démarrage, puis sa reprise et un démarrage Windows de contrôle. La phase VM utilise GRUB EFI standard. Maintenir Secure Boot actif sur le Framework demande une chaîne signée et validée pour ce GRUB. Décider de cette politique avec le modèle réel et la clé de récupération disponible. [Microsoft, modifications de démarrage et BitLocker](https://learn.microsoft.com/en-us/troubleshoot/windows-client/windows-security/suspend-bitlocker-protection-non-microsoft-updates)

## Transférer uniquement les bons fichiers

- Transférer le dernier dépôt validé, historique compris. Un `git bundle create nixos-config.bundle main` exécuté dans le dépôt produit un fichier transportable de la branche et de ses commits. `git clone --branch main nixos-config.bundle nixos-config` en fait une copie. Les modifications non commitées et le fichier matériel ignoré doivent être traités séparément. Conserver le clone dans le dossier personnel de `leona`.
- Une fois le plan validé et les systèmes de fichiers cibles montés sous `/mnt`, la commande de prévisualisation `nixos-generate-config --root /mnt --show-hardware-config` montre le matériel détecté et les points de montage. `--root` désigne la future racine. Le mode d'affichage permet de relire le résultat. Si l'installation graphique a déjà eu lieu, utiliser son vrai `/etc/nixos/hardware-configuration.nix`.
- Comparer le matériel généré sur le Framework avec celui de la VM. Retirer toute option d'invité VirtualBox, QEMU ou VMware ajoutée à la main. Le dépôt commun n'active aucun service d'invité. Réévaluer modules de l'initrd, microcode CPU, firmware Wi-Fi, pilote graphique et GPU hybride. Le générateur détecte les montages et une partie des pilotes, mais ne valide ni les sorties écran ni la veille. Rechercher un profil [nixos-hardware](https://github.com/NixOS/nixos-hardware) uniquement pour la référence exacte. Si un correctif est nécessaire, identifier ce qu'il change et fixer une révision du profil. Garder power-profiles-daemon comme gestionnaire unique tant qu'il convient.

## Installation neuve

Utiliser cette procédure uniquement depuis l’ISO, sur une cible neuve dont la racine et les partitions de démarrage ont déjà été vérifiées et montées sous `/mnt`. Pour une VM existante, suivre la [migration du README](../README.md#migrer-la-vm-virtualbox-existante). Le dépôt suppose un démarrage UEFI avec GRUB et une ESP montée par défaut sur `/boot`.

Depuis la racine du clone validé sur `main`, préparer une copie indépendante pour `leona`. Vérifier d’abord le commit et les modifications locales. Seuls les fichiers commités seront repris. Si Git manque sur l’ISO, `nix-shell -p git` le fournit pour la session. **S’arrêter à la première erreur**, notamment si le dossier de l’utilisateur existe déjà.

```bash
git status --short --branch
git log -1 --oneline
sudo nixos-generate-config --root /mnt
tmp=$(mktemp -d)
repo="$tmp/framework_nix_config"
git clone --no-local --single-branch --branch main "$PWD" "$repo"
git -C "$repo" remote set-url origin https://github.com/leonardecavele/framework_nix_config.git
ln -s ../../../etc/nixos/hardware-configuration.nix "$repo/hardware-configuration.nix"
sudo mkdir -p /mnt/home
sudo mkdir -m 0700 /mnt/home/leona && sudo cp -R "$repo" /mnt/home/leona/
sudo cp -n /mnt/etc/nixos/configuration.nix /mnt/etc/nixos/configuration.generated.nix
sudo nano /mnt/etc/nixos/configuration.nix
```

Remplacer le contenu généré par ce point d’entrée en conservant les éventuelles options locales nécessaires. Le dépôt importe déjà le matériel via le lien relatif et active GRUB. Retirer le bloc `systemd-boot` de l’installateur. Si l’ESP est sur `/boot/efi`, ajouter `boot.loader.efi.efiSysMountPoint = "/boot/efi";` dans le même bloc. Vérifier la racine et les volumes chiffrés éventuels.

```nix
{ lib, ... }:
let
  repo = ../../home/leona/framework_nix_config;
in
{
  imports = [ (repo + "/configuration.nix") ];
  environment.etc."framework/repository".text = lib.mkForce (lib.removePrefix "/mnt" (toString repo));
}
```

Le chemin relatif fonctionne depuis l’ISO et après redémarrage. Seul le chemin enregistré pour Framework Config perd le préfixe temporaire `/mnt`. Un instantané sans `.git` empêcherait la préparation des mises à jour.

Sélectionner la publication du clone sur l’ISO. Vérifier la cible du lien matériel, la valeur du dépôt (`"/home/leona/framework_nix_config"`) et le point de montage EFI attendu avant de lancer l’installation. `nixos-install` copie le canal de root dans la cible.

```bash
sudo readlink -e /mnt/home/leona/framework_nix_config/hardware-configuration.nix
sudo nix-channel --add "$(cat "$repo/nixpkgs-channel")" nixos
sudo nix-channel --update nixos
sudo nix-instantiate --eval --strict -I nixos-config=/mnt/etc/nixos/configuration.nix \
  -E 'let etc = (import <nixpkgs/nixos> {}).config.environment.etc; in [ etc."framework/repository".text etc."framework/esp".text ]'
```

Une fois les valeurs contrôlées et le plan disque validé, installer, donner le clone au compte créé et définir son mot de passe avant de redémarrer. Le mot de passe root demandé par l’installateur est distinct de celui de `leona`. Le changement de propriétaire se limite au nouveau clone et ne suit pas le lien matériel.

```bash
sudo nixos-install --root /mnt &&
  sudo nixos-enter --root /mnt --command '/nix/var/nix/profiles/system/sw/bin/chown -hR leona:users /home/leona/framework_nix_config' &&
  sudo nixos-enter --root /mnt --command '/nix/var/nix/profiles/system/sw/bin/passwd leona'
```

Au premier démarrage, se connecter sur TTY1. Vérifier le clone et les outils avec le compte `leona`.

```bash
cd ~/framework_nix_config &&
  test "$(cat /etc/framework/repository)" = "$PWD" &&
  test -w settings/preferences.json &&
  git status --short --branch &&
  bash tests/fresh-install.sh
```

Pour les reconstructions, utiliser `sudo nixos-rebuild build` avec le point d’entrée de la machine. Un `-I nixos-config="$PWD/configuration.nix"` direct contournerait les réglages EFI locaux. Comparer `cat result/etc/framework/esp` et `cat /etc/framework/esp` avant tout déploiement.

## GRUB, Windows et Minegrub

Réutiliser l'ESP appropriée **sans la formater**. Aligner son point de montage avec `boot.loader.efi.efiSysMountPoint`. Une petite ESP Windows peut manquer de place si huit couples noyau/initrd sont copiés sur `/boot`. Avec une racine ext4 lisible par GRUB, étudier un montage de l'ESP sur `/boot/efi` et conserver `/boot` sur Linux. Si la racine est chiffrée, valider une autre disposition lisible avant installation.

Dans Windows, désactiver Fast Startup et faire un arrêt complet avant les accès Linux aux volumes partagés. Pour avoir un seul menu au quotidien, le firmware doit lancer GRUB en premier. Conserver Windows Boot Manager comme accès direct de secours.

[Le module de démarrage](../modules/boot.nix) utilise GRUB en UEFI. [Framework Settings](settings.md#fonds-et-thèmes-grub) permet de choisir le thème, le délai (cinq secondes par défaut), la résolution et le système par défaut. Windows utilise l’identifiant `framework-windows` uniquement si son chargeur est présent. La limite du menu ne supprime aucune génération. Marathon abrège les libellés, avec le numéro de génération et le mois-jour dans le sous-menu. Par défaut, GRUB utilise **Minimal GRUB Theme** d’aspy606. Une préférence `bootloader.theme` explicite reste prioritaire. GRUB essaie les modes de `gfxmodeEfi` dans l'ordre, de 1920×1080 à 1024×768, puis `auto`. Avec Minegrub, le fond 16:9 garde ses proportions grâce au recadrage centré (`crop`). Si le rendu reste déformé dans VirtualBox, vérifier la mise à l'échelle de la fenêtre. Dans GRUB, appuyer sur `c` et lancer `videoinfo` pour voir les modes exposés par le firmware. Échap revient au menu.

| Entrée | Comportement |
|---|---|
| `NixOS — Current generation` | Démarre par défaut la génération choisie par NixOS. |
| `Windows 11` | Lance Windows Boot Manager uniquement si `/EFI/Microsoft/Boot/bootmgfw.efi` existe sur l'ESP d'où GRUB a démarré. |
| `NixOS — Previous generations` | Affiche le sous-menu natif, jusqu'à huit générations, y compris la courante si elle figure dans la liste. Choisir le numéro, la date et la version voulus. Échap revient au menu principal. |

**Avant installation**, vérifier que les deux chargeurs partageront l'ESP. Sur l'installation montée, vérifier le fichier Microsoft sous `/boot/EFI/Microsoft/Boot/` ou `/boot/efi/EFI/Microsoft/Boot/` selon le montage. GRUB utilise son propre chemin UEFI (`cmdpath`), sans `os-prober` ni recherche sur les autres disques. Si l'ESP est distincte ou si le firmware ne fournit pas la partition, l'entrée Windows peut être absente. Dans ce cas, relever l'UUID de l'ESP Windows pour adapter le chaînage avant déploiement. Dans la VM Linux seule, deux entrées sont normales.

Si Minegrub est sélectionné, Nix récupère [Minegrub de Lxtharia](https://github.com/Lxtharia/minegrub-theme/tree/913bb3bbcc19f3b302a4db7867f1c98d687a7b97/minegrub) à la révision et au SHA-256 du [catalogue](../settings/themes.json). Seul `logo.png` est régénéré. Le script amont dessine `I use NixOS btw!!` avec sa police, son angle et son ombre. La construction retire les marges transparentes superflues en conservant le centre du titre à 400 pixels du bord gauche du fichier. Sinon GRUB comprime l'image sur les écrans étroits. Pour GRUB, Python et Pillow interviennent uniquement à la construction. Le compteur de paquets reste celui du thème, sans service ni téléchargement au démarrage.

La [barre d'options](https://github.com/Lxtharia/minegrub-theme/blob/913bb3bbcc19f3b302a4db7867f1c98d687a7b97/minegrub/theme.txt#L59-L71) se place à 170 pixels du haut de la liste pour deux entrées (`theme.txt`). Le même test EFI qui ajoute Windows sélectionne la variante à trois entrées (`theme.txt.full`, 242 pixels). GRUB réserve au minimum trois lignes dans une liste. Le sous-menu des générations utilise donc toujours cette seconde variante. Les flèches et `Fin` font défiler ensemble le texte et les boutons.

Le [générateur NixOS épinglé](https://github.com/NixOS/nixpkgs/blob/ff8c1669a92f2e940794464130164ea73ed8c9a6/nixos/modules/system/boot/loader/grub/install-grub.pl#L565-L606) gère les noyaux, les initrd et l'ordre des générations. À l'installation, `extraInstallCommands` sélectionne la variante du sous-menu et raccourcit les libellés dans `/boot/grub/grub.cfg`. Le numéro, la date et la version restent visibles dans les boutons de 600 pixels. Seul le suffixe de révision à douze caractères est masqué dans la version.

Après une mise à jour de Nixpkgs, vérifier que les titres générés correspondent encore aux substitutions. Dans une VM UEFI, contrôler le menu à deux entrées, ouvrir les générations, appuyer sur `Fin` puis sur Échap. La barre doit rester sous la dernière ligne et retrouver sa position initiale au retour. Vérifier aussi les trois entrées avec Windows sur la même ESP. Les essais sous QEMU/OVMF avec un exécutable EFI de test valident le chaînage. Le démarrage de Windows et le rendu sur le Framework restent à confirmer sur la machine.

**Si GRUB échoue.** Pour travailler sous Windows, utiliser l'entrée Windows Boot Manager du firmware. Pour Linux, essayer d'abord la génération précédente si le menu est accessible. Si le chargeur est inaccessible, démarrer l'ISO en UEFI et refaire l'inventaire en lecture seule. Après validation et montage de la bonne racine et de la bonne ESP, entrer dans l'installation avec `nixos-enter --root /mnt`. Retirer le thème ou corriger les réglages en cause puis, dans le système cible et avec l'ESP effectivement montée, `nixos-rebuild boot --install-bootloader` réinstalle le chargeur pour le prochain démarrage. Vérifier les deux entrées du firmware. Conserver le répertoire EFI de Microsoft. [Guide du dual boot](https://wiki.nixos.org/wiki/Dual_Booting_NixOS_and_Windows)

## Partage NTFS facultatif

Choisir uniquement le volume d'échange et vérifier qu'il est déchiffré, propre et accessible. `id -u leona` et `id -g leona` donnent les vrais identifiants numériques. Exemple complet d'un **futur** module `modules/shared.nix` à importer après remplacement des trois marqueurs. Le pilote NTFS-3G traite notamment l'état d'hibernation. [Manuel NTFS-3G](https://manpages.debian.org/trixie/ntfs-3g/ntfs-3g.8.en.html)

```nix
{
  boot.supportedFilesystems = [ "ntfs-3g" ];
  fileSystems."/mnt/shared" = {
    device = "/dev/disk/by-uuid/UUID_NTFS_VERIFIE";
    fsType = "ntfs-3g";
    options = [
      "nofail"
      "x-systemd.automount"
      "x-systemd.device-timeout=5s"
      "uid=UID_VERIFIE"
      "gid=GID_VERIFIE"
      "fmask=0177"
      "dmask=0077"
      "windows_names"
      "nosuid"
      "nodev"
      "noexec"
    ];
  };
}
```

Le premier accès déclenche le montage, un volume absent laisse le système démarrer et son accès peut échouer après le délai. Les masques donnent au compte propriétaire lecture/écriture des fichiers et traversée des dossiers. Vérifier le résultat avec `findmnt /mnt/shared` après un premier `ls /mnt/shared`. Tester un petit fichier dans les deux sens avec arrêt complet entre systèmes. Si Windows a hiberné ou si le pilote refuse l'écriture, reprendre Windows, y fermer les fichiers et faire un arrêt complet. Éviter les montages forcés. Garder projets Git, binaires Linux, venv et store sur Linux.

## Recette sur le portable

| Essai | Résultat à observer |
|---|---|
| Trois démarrages | GRUB lance NixOS et Windows. Le firmware lance aussi Windows directement. |
| Alimentation | Charge, batterie et profils fonctionnent. Test de veille/réveil sur batterie puis sur secteur. |
| Radio et audio | Connexion Wi-Fi, reconnexion après veille, Bluetooth, casque, haut-parleurs et micro testés. Activer Bluetooth explicitement si le matériel en a besoin. |
| Périphériques | Webcam, touchpad, touches Fn, luminosité et écrans externes testés, y compris après reconnexion ou veille. |
| Firmware | Vérifier le support de la référence via fwupd/LVFS et Framework avant toute mise à jour. |
| Développement | Compiler un projet de 42, restaurer un point d'arrêt GDB, déboguer un script de venv dans Neovim, lancer les tests Cargo et vérifier Compose. |

## Phase 3 sur le NAS Debian

Préparer un partage SMB avec un compte dédié et un répertoire inscriptible. Les [sauvegardes chiffrées](backups.md) réutilisent ce profil uniquement sur le réseau approuvé. La réinstallation demande la clé de récupération conservée séparément. Tester une restauration avant de dépendre de cette copie.

Pour les dépôts privés, un dépôt Git bare via SSH suffit aux opérations clone/push/pull. Forgejo ou Gitea deviennent intéressants si des tickets, revues ou droits d'équipe sont nécessaires. Un dépôt distant ne conserve pas les fichiers non suivis, et des réécritures peuvent s'y propager. Inclure les dépôts du NAS dans une politique de sauvegarde distincte.

## Validation sur le Framework

Faire l’inventaire réel ensemble avant de décider d’un changement de firmware, EFI, partition, chiffrement ou swap. Les commandes suivantes ne changent aucun volume. Éviter de publier les résultats bruts.

```bash
cat /sys/class/dmi/id/{product_name,product_version,board_name,bios_version}
lscpu
free -h
lsblk -o NAME,TYPE,SIZE,FSTYPE,MAJ:MIN,MOUNTPOINTS
swapon --show
cat /sys/power/{state,disk,resume,resume_offset}
swaymsg -t get_outputs
swaymsg -t get_inputs
```

Comparer la référence avec les [guides du constructeur](https://guides.frame.work/) et le [répertoire Framework de nixos-hardware](https://github.com/NixOS/nixos-hardware/tree/master/framework). Revoir les particularités du modèle et du noyau avant d’ajouter un réglage. Le matériel NixOS généré pour la VM ne doit jamais remplacer celui du portable. Conserver une seule gestion des profils d’énergie.

Dans `framework-settings → Hardware & power`, procéder dans cet ordre.

- **Battery & charge limit** affiche la source secteur si disponible, le niveau et la limite lue. Un contrôle n’est proposé que si UPower déclare le support et son état. Il active ou désactive les seuils du constructeur. Relire le résultat et le vérifier après le prochain démarrage choisi. Si seul le BIOS propose la limite, relever le modèle, chercher **Battery Charge Limit** dans son guide, noter la valeur initiale et convenir du changement avant toute écriture. Aucun accès direct au contrôleur embarqué. Dans **Framework Config → Desktop**, régler les alertes Mako de décharge, initialement 20 % et 10 %. Une recharge réarme les seuils.
- **Sleep & hibernation** donne la mémoire, les états noyau, Secure Boot quand lisible, le verrouillage du noyau, les swaps et la reprise. La zram seule est insuffisante. Il faut un espace persistant suffisant pour l’image et un chemin de déchiffrement accessible dès l’initrd. Vérifier la clé persistante et, pour un fichier, l’offset physique selon son système de fichiers. Un swap chiffré avec clé aléatoire renouvelée à chaque démarrage ne convient pas. Ne pas désactiver Secure Boot pour contourner un refus. Le diagnostic peut être conservateur si le système utilise un mécanisme de reprise dynamique.
- Les actions **Hibernate** et **Suspend then hibernate** demandent la capacité logind, l’état noyau `disk` et une cible active correspondant à la reprise. Après confirmation, les réglages revérifient les autorisations et les blocages de mise en veille, puis demandent le verrouillage avant la veille. Leur présence ne prouve ni la capacité libre ni le fonctionnement du firmware. Valider d’abord les volumes, la reprise et le verrouillage. Sauvegarder le travail, démonter les supports partagés et attendre un accord pour un essai réel. Après reprise, vérifier mot de passe, son, écrans et réseau. Garder la veille et le capot inchangés jusque-là. [Hibernation Linux](https://docs.kernel.org/power/swsusp.html)
- **Pendant une hibernation, ne jamais modifier depuis l’autre OS un volume encore utilisé par la session hibernée.** Reprendre d’abord le même système et l’arrêter complètement avant de basculer. Cela vaut aussi pour Windows et son démarrage rapide. Ne pas forcer un montage NTFS.
- **Display profiles** part des sorties Sway. Choisir l’écran interne seul, l’externe seul ou **Desktop** pour étendre. Ajuster position logique, mode annoncé avec fréquence et échelle. **Preview** arme d’abord un minuteur indépendant de 25 secondes. Laisser expirer une première fois. **Keep** enregistre un profil par ensemble de connecteurs. Une fenêtre ouverte avant l’expiration ne peut ni confirmer ni annuler l’aperçu suivant. Une autre combinaison d’écrans ayant les mêmes noms peut nécessiter un nouvel examen. Tester le branchement, une sortie inconnue, le débranchement, le fond, les bureaux puis le capot et la reprise. En cas d’écran noir, attendre le retour. Depuis un terminal de la session, `systemctl --user stop kanshi.service` puis `swaymsg 'output * enable'` réactivent les sorties. Depuis un TTY du même compte, obtenir la socket avec `systemctl --user show-environment | grep '^SWAYSOCK='` puis utiliser `swaymsg -s /chemin/de/la/socket 'output * enable'`.
- **Input, microphone & camera** inventorie les périphériques. Vérifier au clavier physique Fn, volume, coupure micro et luminosité. Contrôler déplacement, clic, glisser, défilement à deux doigts et redimensionnement dans Sway. Tester le micro et la webcam seulement dans une application choisie, vérifier l’effet des interrupteurs matériels et retirer les permissions après essai. Pour l’empreinte, identifier le lecteur et vérifier le support libfprint avant toute proposition. Le mot de passe reste disponible.
- **Firmware status** consulte les périphériques et les métadonnées en cache. Un cache vide ou périmé ne prouve rien. Vérifier le modèle, le secteur et le plan de récupération avant de décider séparément d’une actualisation ou d’une installation. Aucune installation automatique.
