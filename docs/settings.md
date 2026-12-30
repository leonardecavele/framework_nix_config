# Framework Config

Sous Sway, les commandes sans argument ouvrent les [fenêtres GTK](desktop.md). Ajouter `--gui` pour ouvrir une page précise, par exemple `framework-config --gui --section editors`. Les appels historiques avec arguments et les exemples ci-dessous gardent la vue terminal. Ajouter `--tui` pour la demander explicitement. Les deux vues partagent la validation, les brouillons, les journaux et les opérations.

`framework-settings` pilote la [session et les appareils](daily.md) sans avoir besoin du clone. Les anciennes commandes avec `--section`, `--app`, `--repo`, `--embedded` ou `--read-only` restent compatibles. `framework-settings --page quick --read-only` consulte la session. `F1` passe à la vue associée. `Échap` referme le panneau superposé et conserve le brouillon.

`framework-config` ouvre en anglais les préférences du poste. La commande est fournie par la génération NixOS qui inclut ce dépôt. La lancer avec son compte habituel. La consultation, l’édition, Git et la construction se font sans sudo. Fermer la fenêtre ne déclenche aucune reconstruction.

```bash
framework-config --read-only
framework-config --gui --section updates
framework-config --tui --section updates
framework-config --section appearance
framework-config --section bootloader
framework-config --section neovim
framework-config --section keybindings --app neovim
framework-config --section keybindings --app sway
```

Dans Neovim, `:Settings` et `:Settings keybindings` ouvrent les deux pages de l’éditeur dans un terminal temporaire. Pour consulter, utiliser `:Settings!` ou `:Settings! keybindings`. Ces terminaux restent séparés d’une édition masquée. `:Shortcuts` décrit les touches de la session en cours. L’activation immédiate et le retour arrière sont désactivés dans le terminal intégré.

La commande choisit dans l’ordre `--repo /chemin/du/clone`, `FRAMEWORK_SETTINGS_REPO`, le chemin inscrit dans `/etc/framework/repository`, puis `~/framework_nix_config`. Si le clone a déménagé, indiquer son chemin et vérifier aussi l’import dans `/etc/nixos/configuration.nix`. Utiliser uniquement un clone de confiance. La construction évalue tout le code Nix du poste, y compris les changements locaux hors des préférences.

## Modifier un réglage

Depuis **Overview**, ouvrir **Boot menu**, puis **GRUB theme**. Parcourir les captures avec `j` et `k`, choisir avec `Entrée` puis taper `F2`. Relire le thème actif, la cible et le moment où elle prendra effet. **Save & Apply** enregistre, construit une génération et prépare son démarrage. Attendre la confirmation avant de redémarrer. **Save only** ne met pas à jour GRUB.

| Navigation | Effet |
|---|---|
| Clic, flèches, `j` / `k`, `gg` / `G`, `Ctrl+d` / `Ctrl+u` | Parcourir la liste, sauter au début ou à la fin, avancer ou reculer d’une demi-page. |
| `Entrée` ou `l`, `Espace` | Ouvrir la ligne ou basculer une option booléenne. |
| `/` ou `Ctrl+f` puis `Entrée`, `n` / `N` | Chercher dans toutes les sections puis parcourir les résultats. Dans le sélecteur, `/` filtre par nom ou auteur. |
| `F4`, `F6` | Filtrer par application, catégorie, écarts aux défauts ou réglages avancés. Prévisualiser le thème ou le fond. |
| `F2`, `F3`, `F8` | Examiner l’application automatique, ouvrir les actions, construire seulement. |
| `Tab` / `Maj+Tab`, `Échap` ou `h`, `q`, `?` | Changer de zone, revenir, fermer ou consulter l’aide. Une confirmation démarre sur **Cancel**. |

Dans un champ, les lettres restent du texte. `Échap` annule. Pour les raccourcis, **Record** remplace la touche principale en gardant les alternatives, **Add key** en ajoute une. Les conflits connus sont évalués pendant la saisie et à la validation. Le terminal ou le bureau peut intercepter une combinaison avant l’enregistrement.

**Active** vient de la génération en cours, **Saved** du clone, **Draft** de la valeur proposée et **Profile** du prochain profil s’il diffère. **!** signale un diagnostic. **Next boot pending** indique un profil différent de `/run/current-system`. `F3` → **Changes and validation** actualise les instantanés. Une génération différente peut contenir les mêmes réglages. Le choix au démarrage reste déterminant. Les fichiers XDG personnels restent prioritaires et un processus déjà lancé peut conserver son ancienne configuration.

Un avertissement explique le risque et permet de continuer après relecture. Une erreur bloque l’enregistrement et le déploiement. **Reset one setting**, **Reset section** et **Reset all** présentent les différences avant de restaurer les défauts dans le brouillon. Dans les résultats de recherche, **Reset section** cible la section du réglage sélectionné. **Discard unsaved changes** revient aux préférences enregistrées. Aucun de ces choix ne lance une construction.

## Périmètre

Le [schéma](../settings/schema.json) définit les préférences et les actions clavier, dont certaines en consultation. Certaines lignes dépendent de l’application, du thème ou du mode avancé.

| Section CLI | Réglages |
|---|---|
| `overview` | Accueil, accès aux catégories et compte des modifications. |
| `general` | Nom du poste, langue, clavier console et Sway, fuseau parmi les choix proposés. Vérifier la saisie du mot de passe avant de changer de disposition. |
| `appearance` | Fond, verrouillage, palette, tailles, opacités, géométrie du flottant et barre. **Preview desktop defaults** propose uniquement les écarts visuels. |
| `bootloader` | Thème, délai, résolution, système par défaut, nombre de générations affichées, texte Minegrub et disposition Particle. |
| `keybindings` | Sway, Kitty, Zellij, Bash/Readline et Neovim, y compris panneaux, LSP, débogage et Codex. [Édition et limites](shortcuts.md#framework-settings-et-framework-config). |
| `neovim` | Transparence, numéros, guide, souris, indentation, annulation persistante, diagnostics et complétion initiaux, explorateur, indicateurs Git, dimensions des panneaux et aperçu de refactorisation. |
| `terminal` | Taille, opacité, marges et ligatures de Kitty, cadres et persistance Zellij, accueil Macchina, branche Git et historique Bash. |
| `desktop` | Bordures, intervalles, séparation, démarrage du terminal, disposition de Firefox, notifications et délai de verrouillage. Le verrou avant veille reste obligatoire. |
| `applications` | Default apps par famille de fichiers, Feishin et son thème initial, Vimium, préférence claire des sites dans Firefox, btop. Un profil Feishin existant conserve ses choix. |
| `editors` | Éditeur global ou par langage, activation individuelle des IDE, IdeaVim et [apparence JetBrains](desktop.md#jetbrains). |
| `development` | Rust, Clang, outils Python, attachement LSP, Bear, Docker et Codex. GCC, Python et debugpy restent disponibles. Les shells de projet gardent leurs propres dépendances. |
| `system` | Maintenance, conservation des générations système, collecte des chemins inutilisés, fréquence et déduplication. Les actions donnent accès aux versions installées, générations, révision Nixpkgs, journaux et opérations système. |
| `updates` | [Framework Update](#framework-update), version actuelle, vérifications et installation au prochain démarrage. |

Les comptes, secrets, connexions Navidrome, profils du navigateur, partitions, règles de sécurité, services arbitraires, commandes de lancement de projet et la sélection libre de paquets restent hors du formulaire. Les palettes détaillées et les options internes des plugins restent dans leurs modules. **Sync pinned Nixpkgs channel** synchronise le canal racine `nixos` avec [la publication choisie](../nixpkgs-channel). Changer de publication reste une décision de maintenance distincte. Si une construction ordinaire indique une divergence de version, comparer `cat nixpkgs-channel` avec `nix-instantiate --eval -E '(import <nixpkgs> {}).lib.version'`. Vérifier `NIX_PATH` et le canal racine avant de réessayer. Framework Config refuse d’activer un résultat différent de la révision présentée.

## Enregistrer, construire et publier

`F2` compare aussi les changements déjà enregistrés, même après fermeture. Les fichiers natifs sont produits par Nix, donc une modification destinée au système nécessite une construction. Si la cible correspond déjà au profil, l’outil évite de reconstruire. Un instantané incompatible ou un profil inconnu limite la proposition à l’enregistrement seul.

- Un thème, une option de démarrage, un changement de session (Sway, apparence, paramètres généraux ou Docker), une génération déjà en attente ou un lancement depuis Neovim font préparer le prochain démarrage. Une seule construction couvre le lot. La session en cours reste ouverte.
- Les autres préférences peuvent être activées immédiatement après confirmation. Toute la configuration est concernée. Rouvrir les applications concernées, démarrer un nouvel interpréteur ou une nouvelle session Zellij selon le message affiché.
- Après préparation du démarrage dans l’interface autonome, **Restart now…** nécessite une seconde confirmation. On peut fermer sans redémarrer. La publication Git reste facultative.
- Si l’application échoue ou est interrompue, examiner `F3` → **Previous operations**, corriger le problème puis rouvrir `F2`. Le fichier privé `last-apply` conserve l’empreinte des préférences et la dernière étape. Des liens système à jour ne prouvent pas à eux seuls la réussite d’une activation interrompue.

Les choix explicites de `F3` restent disponibles.

| Action | Conséquence après confirmation |
|---|---|
| **Save only** | Écrit uniquement `settings/preferences.json` après validation. |
| **Build only** | Enregistre puis exécute `nixos-rebuild build` dans un répertoire temporaire. Vérifie le chemin du dépôt et l’instantané du résultat. |
| **Build & Apply** | Même construction, puis `sudo nixos-rebuild switch --store-path …` sur le résultat exact. Contrôle le profil système et `/run/current-system`. Cette action peut fermer Sway, Kitty, Zellij ou Neovim. |
| **Apply on next boot** | Même construction puis `sudo nixos-rebuild boot --store-path …`. Met à jour le profil et le menu de démarrage. La session en cours reste active. Aucun redémarrage automatique. |
| **Roll back the system** | Bascule immédiatement vers le profil précédent. Les préférences du clone restent en place. Vérifier les générations avant cette opération, surtout après un `boot`. |

Le point d’entrée habituel est `/etc/nixos/configuration.nix` quand il correspond au dépôt installé. Pour un autre clone, l’outil utilise son `configuration.nix` et son fichier matériel. Relire le chemin affiché avant confirmation. La demande sudo arrive après la construction, pour la seule opération privilégiée. Une action combinée effectue une construction. Une nouvelle demande séparée réévalue le dépôt et bénéficie du cache Nix.

Travailler avec un clone personnel. L’application vérifie le propriétaire, le type et les droits en écriture du répertoire, de `settings/`, de `configuration.nix` et de `settings/preferences.json`, y compris après authentification. Éviter les droits en écriture pour le groupe ou les autres. Ce contrôle ne certifie ni les modules importés ni les hooks Git. Relire le code Nix du dépôt et de son point d’entrée avant de lui accorder les privilèges du système. Ne jamais lancer l’interface avec sudo.

Après application, choisir **Review Git diff**, relire le diff puis confirmer **Commit** avec un titre en anglais. **Push** fait l’objet d’une confirmation séparée. Un refus ou un échec Git laisse le déploiement local en place. Le parcours des préférences publie uniquement `settings/preferences.json` sur `main`. Le parcours de mise à jour propose séparément le seul fichier `nixpkgs-channel`. Le fichier doit avoir été propre à l’ouverture et ne pas avoir de changement déjà indexé. Les autres fichiers, même indexés, restent en place. Git utilise l’identité et les accès déjà configurés. Si le fichier était déjà modifié, le traiter séparément après examen.

Avant publication, vérifier les URL de `origin` en local. L’outil exige une adresse unique identique pour la lecture et l’envoi. Une adresse d’envoi distincte ou multiple nécessite de publier manuellement après vérification. Garder les identifiants hors des URL.

L’édition fonctionne hors ligne. Une construction peut avoir besoin de téléchargements. Un échec de publication conserve le commit local. **Retry pending push** vérifie que le commit est encore en tête et que `origin/main` correspond à son parent, ou reconnaît un envoi déjà reçu. Une divergence requiert une réconciliation manuelle. L’application n’effectue ni fusion, ni rebase, ni envoi forcé.

## Fonds et thèmes GRUB

Le sélecteur embarque les captures réelles de GRUB sous OVMF en 1920×1080, avec une entrée Windows de test. Chaque thème du catalogue dispose d’un aperçu hors ligne et Particle-circle en a deux. Le rendu de référence ne simule ni le texte personnalisé ni le firmware du poste. Dans Kitty, y compris via le Zellij testé, `i` alterne entre l’image et les caractères colorés. Dans Neovim ou sans Kitty détecté, le rendu utilise les caractères. Les petits terminaux conservent le texte. Les imports locaux peuvent être inspectés avec **View layout**. `F6` sur le fond du bureau ouvre le fichier local dans Firefox.

| Source et auteur | Version et licence annoncée | Adaptation ou contrainte |
|---|---|---|
| [Minimal GRUB Theme](https://www.gnome-look.org/p/2353413/) · aspy606 | 2026-03-29 · MIT | **Par défaut.** Fond noir, entrées grises et sélection blanche. |
| [Minegrub](https://github.com/Lxtharia/minegrub-theme) · Lxtharia | `913bb3bb` · MIT | Texte initial `I use NixOS btw!!`. Deux ou trois entrées, fond recadré. |
| [GRUB standard](https://www.gnu.org/software/grub/) · GNU | Nixpkgs · GPL-3.0+ | `standard` désactive le thème. Choix de secours. |
| [Blue Screen of Life](https://www.gnome-look.org/p/2370581/) · harishnkr | 1.1 · GPL-3.0 | Texte de taille fixe, 1080p conseillé. |
| [CRT TV](https://www.gnome-look.org/p/2327049/) · bulat-ch | v0.25.10.27 · GPL-3.0 | Variantes 1024×768, 1920×1080 et 2560×1440. |
| [Marathon Map Screen](https://www.gnome-look.org/p/2359563/) · Woysful | 1.0.0 · GPL-3.0 | 1600×900, 1920×1080 ou 2560×1440. Titres courts pour le menu étroit. Numéro unique et date mois-jour pour les générations. |
| [Particle-circle](https://www.gnome-look.org/p/2272739/) · yeyushengfan258 | 2025-03-18 · GPL-3.0 | `sidebar` ou `window`, images 1080p, 2K et 4K. Un doublon de casse est écarté pour FAT. |
| [OldBIOS](https://www.gnome-look.org/p/2072033/) · blausht | v1.0 · BSD, variante non précisée | Sélecteur de 568 pixels, sans image de fond. Vérifier la licence avant redistribution. |
| [LainGrubTheme](https://www.gnome-look.org/p/2302085/) · uiriansan | 1.0.1 · GPL-3.0 | Conçu en 1080p. Ancrages relatifs pour les petits écrans. |
| [BGRT](https://www.gnome-look.org/p/2170197/) · logonoff | 2.0.1 · GPL-3.0 | Menu noir et icônes amont. Le logo ACPI propre à la machine de l’auteur ne fait pas partie des ressources. |

**Minimal GRUB Theme** (`minimal`) conserve la police et les couleurs d’aspy606. Nix corrige le nom interne de la police et l’ancrage du menu. La fiche ne précise pas de numéro de version. Le catalogue fixe la date et le SHA-256. Aucun installateur tiers n’est exécuté. Réinitialiser **Boot menu → GRUB theme** pour retrouver le défaut puis confirmer `F2`.

Le [catalogue](../settings/themes.json) précise versions, archives, empreintes et aperçus. Nix récupère les ressources nécessaires à la variante choisie. En 720p, CRT combine la petite police et le cadre 16:9 de deux archives épinglées. Pour les sources OpenDesktop à URL temporaire, il recherche le nom exact du fichier puis impose le SHA-256. Une suppression ou un changement du fichier fait échouer la construction. Le choix de variante suit la résolution demandée. Un mode de repli du firmware peut donc donner une géométrie différente. [UEFI, Windows et générations](migration.md#grub-windows-et-minegrub).

Dans **Actions**, importer un PNG ou JPEG non animé (320×200 minimum, 24 mégapixels maximum), un dossier de thème, un ZIP ou un TAR pris en charge. Le sélecteur accepte un chemin local. Limites de 24 Mio par fichier ou archive, 48 Mio décompressés et 512 entrées. Un thème doit contenir un unique `theme.txt` de 64 Kio au plus, un `boot_menu` et ses ressources locales PNG, JPEG ou PF2. Les liens, chemins sortants et fichiers spéciaux sont refusés. Aucun installateur importé n’est lancé. Le contrôle structurel ne garantit pas la compatibilité avec tous les parseurs GRUB.

Les imports refusent notamment les liens symboliques, les liens physiques multiples et les fichiers spéciaux. Nix peut dédupliquer les fichiers déjà validés dans son store. Utiliser des sources de confiance et des images sans données privées, métadonnées comprises. Les ressources sélectionnées seront lisibles dans le store. La copie gérée dans `settings/local/local-<SHA256>/` reste hors Git, même après réinitialisation. Seul son identifiant peut apparaître dans les préférences publiées. **Sauvegarder cette copie séparément** et la restaurer sur chaque machine avant de construire, ou revenir à une ressource intégrée. L’export portable remplace les références locales par les défauts. Il ne remplace jamais un fichier existant. Avant toute redistribution manuelle, examiner licence, taille et contenu.

## Édition manuelle et secours

Le fichier [preferences.json](../settings/preferences.json) contient uniquement les écarts aux défauts. Exemple valide à fusionner avec ses propres valeurs avant construction.

```json
{
  "version": 1,
  "values": {
    "desktop.gaps": 8,
    "terminal.opacity": 0.85,
    "keybindings.sway.browser": ["Super+o", "Super+Shift+o"]
  }
}
```

Retirer une clé rétablit sa valeur initiale. `{"version":1,"values":{}}` rétablit tous les défauts. Sauvegarder d’abord le fichier existant. Une version future ou une clé inconnue bloque la lecture. La version 0 accepte les anciens raccourcis simples et les convertit en listes à l’enregistrement explicite. **Import preferences** et **Preference history** proposent une comparaison avant restauration dans le brouillon. L’historique lit jusqu’à 80 commits Git du fichier avec les défauts du schéma courant.

Les brouillons et journaux privés se trouvent sous `$XDG_STATE_HOME/framework-settings/`, par défaut `~/.local/state/framework-settings/`, dans un répertoire par clone. En cas de conflit, conserver le brouillon, rouvrir le dépôt et comparer via **Recover draft**. Examiner **Previous operations** après une interruption. Une construction échouée peut laisser les préférences enregistrées. Une activation interrompue peut être partielle.

Depuis un TTY, même si l’interface est indisponible, contrôler les cibles et reconstruire après correction du JSON avec le point d’entrée du poste.

```bash
readlink -f /run/current-system
readlink -f /nix/var/nix/profiles/system
sudo nixos-rebuild list-generations
nixos-rebuild build
```

Après contrôle, `sudo nixos-rebuild boot` prépare le prochain démarrage. Si nécessaire, sélectionner **NixOS — Previous generations** dans GRUB ou, pour revenir immédiatement au profil précédent, utiliser `sudo nixos-rebuild switch --rollback` depuis un TTY. Conserver une génération fonctionnelle. Un retour arrière ne restaure ni les données personnelles ni le fichier du dépôt. Voir aussi les [tests reproductibles](verification.md#framework-settings).

## Maintenance et retour arrière

`framework-settings → Maintenance` propose l’inventaire du système et des services, la place libre sur `/boot` et `/nix`, l’état de la dernière sauvegarde et le dernier arrêt du service de collecte connu pendant ce démarrage. Une sortie du service ne prouve pas sa réussite. Vérifier `journalctl -u nix-gc.service -n 30`. Les caches utilisateur sont mesurés seulement sur demande. Aucune somme de fermetures partagées ni démarrage du démon Docker.

### Framework Update

`F5` relit le résultat local. **Check & prepare** peut interroger le réseau et construire une génération. Le bouton **Update report** reste dans la barre du bas de Config, même sur une petite fenêtre. Dans le terminal, utiliser **View or export report…**. En lecture seule, seule la consultation est proposée pour ce rapport.

Si l’action de préparation ou de revue manque, lire l’indication sur la page. Comparer les préférences dans **Overview** et consulter **Previous operations** en cas de déploiement incertain. Revenir aux préférences pour utiliser `F2` ou `F8`. Un système actif inconnu, une sélection pour le prochain démarrage ou un brouillon peuvent empêcher la préparation.

Dans **Framework Config → Updates**, ouvrir **Update report** pour lire le dernier contrôle, les versions suivies, l’espace libre, la dernière sauvegarde connue et la politique de conservation. Une copie privée peut être exportée dans le dossier d’état du clone. Avant de la partager, relire les éventuels messages d’erreur. Le rapport ne contient ni le journal de construction ni le contenu des sauvegardes.

| Ce que tu vois | Ce que tu peux faire |
|---|---|
| **Check & prepare** | Chercher la dernière publication de la même série stable et la construire si elle est plus récente. La fenêtre peut se fermer. Le service utilisateur continue. |
| **Building** ou **Verifying** | Continuer à travailler. Le résultat apparaît dans le panneau et par notification. Le clone, le profil, GRUB et les canaux restent intacts. |
| **Ready for review** | Ouvrir **Review update**. Vérifier la version, les changements signalés et les sauvegardes. Fermer le dialogue conserve le résultat sans rien installer. |
| **Install for next boot** | Après confirmation et authentification, sélectionner le résultat vérifié pour le prochain démarrage NixOS, enregistrer `nixpkgs-channel` puis synchroniser le canal `nixos` de root. Annuler la demande de mot de passe conserve la préparation vérifiée. Git reste facultatif. |
| **Scheduled for next boot** | Redémarrer à son rythme et sélectionner NixOS si Windows est le choix par défaut. Une autre génération en attente bloque la préparation. |
| **Action needed**, **Update stopped** | Lire le motif, consulter **F3 → Previous operations** et corriger le problème. Relancer **Check & prepare**. |

**Par défaut**, un minuteur de session sur secteur consulte l’échéance dix minutes après le lancement de Sway puis toutes les six heures. Après un succès, le délai est de sept jours. Après un échec, il est d’un jour. Le minuteur ne réveille pas le portable. Le bouton manuel ignore ces délais et la condition d’alimentation. Désactiver **Maintenance → Prepare stable updates weekly** puis déployer cette préférence pour conserver uniquement le bouton manuel. **Settings → Maintenance → Compare releases only** permet une comparaison légère sans construction.

La préparation exige la version déployée du gestionnaire, le clone indiqué par `/etc/framework/repository` sur `main`, des sources conformes à la génération active et des préférences déjà appliquées. Après un changement des modules, du matériel ou des scripts, examiner et déployer ces modifications séparément. La vérification s’arrête si le montage EFI est absent, si `/nix` dispose de moins de 4 Gio avant construction ou si la partition EFI ou `/boot` ont moins de 64 Mio disponibles. Ces seuils sont des minimums. Une mise à jour des IDE peut demander bien davantage.

Le rapport compare une sélection de composants, dont noyau, Firefox, Neovim et Rust s’il est activé. Les contrôles lancent Sway en validation, Zellij avec le KDL construit et Neovim sans interface, dans un dossier personnel temporaire. Ils ne valident ni la connexion, ni le matériel, ni les projets personnels. L’installation revérifie le résultat après une nouvelle évaluation Nix. Le cache sert quand il est disponible. Les canaux personnels et fichiers de projet restent en place. Les projets qui utilisent le canal système par défaut peuvent voir de nouvelles versions.

### En cas de problème

Config refuse aussi un changement du chemin EFI entre le système actif et la génération proposée, même si les deux partitions sont montées. Si le montage manque ou change, vérifier que l’import dans `/etc/nixos/configuration.nix` conserve les réglages locaux. Lire `cat /etc/framework/esp`, `findmnt --mountpoint /boot` et, pour une partition imbriquée, `findmnt --mountpoint /boot/efi`. Comparer avec `/etc/fstab` et `hardware-configuration.nix`. Un dossier `/boot` sur la racine est normal avec une ESP montée dans `/boot/efi` si aucun montage séparé de `/boot` n’est déclaré. Une construction seule reste possible.

Même après un `git pull` propre, une modification d’un fichier déployé peut bloquer la préparation. Le message précise le fichier concerné. Examiner la nouvelle configuration et la déployer séparément avant de relancer la mise à jour. Le gestionnaire revérifie aussi le dernier déploiement, la durée de validité de sept jours et la présence du résultat après authentification. Si la préparation a expiré, relancer **Check & prepare**. Si un déploiement a été interrompu, commencer par **F3 → Previous operations** et vérifier la génération en attente.

- **Préparation bloquée** — Consulter `systemctl --user status framework-update.service` ou `journalctl --user -u framework-update-weekly.service -n 40`. Pour vérifier le minuteur, utiliser `systemctl --user list-timers framework-update-weekly.timer`. L’installation reste indisponible dans Neovim et en lecture seule.
- **Échec après authentification** — Vérifier le profil et GRUB avant toute nouvelle action. La sélection du profil, l’écriture locale et la synchronisation du canal sont trois opérations distinctes. Si le profil a changé, comparer `cat /nix/var/nix/profiles/system/etc/framework/release` avec `cat nixpkgs-channel`. Rétablir la bonne publication après examen en cas de divergence, puis utiliser **F3 → Sync pinned Nixpkgs channel**. Cette dernière commande ne reconstruit rien.
- **Problème au démarrage** — Choisir une génération précédente dans GRUB. Un retour arrière ne restaure ni le clone Git ni les fichiers personnels. Réconcilier la version du dépôt avec la génération choisie avant de reconstruire. Consulter le [guide des sauvegardes](backups.md).
- **Nouvelle série NixOS** — La migration reste manuelle. Lire les notes, modifier la publication officielle immuable, synchroniser, construire et [vérifier](verification.md) dans la VM. Garder `system.stateVersion` inchangé sauf migration explicitement requise.

### Trois limites différentes

- Le nombre d’entrées GRUB règle l’affichage du menu. Une entrée Windows conditionnelle n’est pas une génération Linux. **Next NixOS** désigne la cible du profil, même si Windows est choisi par défaut.
- Le profil système garde ses générations tant qu’aucune suppression n’est demandée. **Weekly system profile cleanup** est désactivé par défaut. **Newest system generations to keep** ne descend pas sous huit. **Rescue generation number** protège un numéro du poste, `0` signifie aucun. Revalider ce numéro lors d’un transfert sur une autre machine.
- Le GC libère uniquement des objets sans racine. Une génération conservée protège sa fermeture. Une racine supplémentaire garde des chemins dans le store sans créer une entrée de profil ou de menu. La collecte hebdomadaire existante est indépendante du nouveau service.

Examiner **Protected generations & cleanup preview** ou `sudo framework-generations` si la partition de démarrage est protégée. La commande sans option consulte uniquement. Vérifier les numéros avant d’activer la politique via `F2`. Le plan affiché concerne le profil avant reconstruction. La tâche hebdomadaire recalcule les candidats à chaque passage, sans nouvelle question. Ne pas activer pendant une maintenance manuelle.

Elle protège aussi les générations correspondant aux systèmes actif et démarré, la cible du prochain démarrage, le secours et les entrées NixOS identifiées dans GRUB. L’absence de l’ESP configurée (`/boot` ou `/boot/efi`), celle d’un `/boot` séparé déclaré dans `fstab`, une entrée de menu ambiguë, une cible invalide ou un conflit détecté interrompt le travail. L’outil simule d’abord la suppression des seuls numéros candidats, revérifie le profil sous verrou puis laisse `nix-env` prendre son propre verrou. Il ne supprime aucun profil personnel, volume Docker ou cache de travail. Examiner `journalctl -u framework-retention.service` après incident. Une intervention manuelle concurrente entre deux contrôles reste possible. Ne pas modifier le profil ni le menu en parallèle.

### Revenir à un état connu

- Avant déploiement, annuler le brouillon ou revenir au contenu enregistré. Le schéma reste en version 1. Les nouvelles clés absentes prennent leur valeur par défaut. Pour réutiliser un ancien clone, restaurer sa version correspondante de `settings/preferences.json` après avoir sauvegardé les personnalisations. Les anciens outils peuvent refuser des clés récentes.
- Après déploiement, choisir une génération connue dans **Previous** ou **NixOS — Previous generations**. Si le secours manque dans GRUB, démarrer une autre entrée fonctionnelle et vérifier `sudo nix-env -p /nix/var/nix/profiles/system --list-generations` puis `readlink -f /nix/var/nix/profiles/system-42-link` en remplaçant `42` par le numéro réellement retenu. Vérifier aussi l’ESP et sa place libre.
- Uniquement après décision explicite de rétablir ce profil, `sudo nix-env -p /nix/var/nix/profiles/system --switch-generation 42` sélectionne la génération. `sudo /nix/var/nix/profiles/system/bin/switch-to-configuration boot` régénère alors le menu pour le prochain démarrage. Contrôler le résultat avant de redémarrer. Si aucun système ne démarre, suivre le [secours par ISO](migration.md). Le retour arrière ne restaure ni les données utilisateur ni les accès privés.
- Les dossiers de projets, de restauration et les comptes demeurent dans le home. En revenant à une génération antérieure à IdeaVim, vérifier `readlink ~/.ideavimrc`. Si le lien géré cible un fichier désormais absent, déplacer ce lien vers un nom libre en gardant intact tout fichier personnel.

[Gestion des générations Nix](https://nix.dev/manual/nix/stable/command-ref/nix-env/delete-generations.html)

## Choisir les IDE avant une première installation

Sur un clone neuf, le fichier `settings/preferences.json` avec `{"version":1,"values":{}}` active les quatre IDE disponibles et garde Neovim comme éditeur initial. Pour une installation légère où `framework-config` n’est pas encore installé, ouvrir le fichier avec `nvim`. Intégrer seulement ces clés dans `values` et conserver les autres choix existants.

```json
{
  "version": 1,
  "values": {
    "editors.pycharm": false,
    "editors.goland": false,
    "editors.rustrover": false,
    "editors.webstorm": false
  }
}
```

CLion reste désactivé par défaut. Toute activation isolée d’un IDE se fait ensuite sous **Editors**. Valider le diff, la place libre et la publication avant de construire. Les dépendances d’un projet restent dans ce projet.
