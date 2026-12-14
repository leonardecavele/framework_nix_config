# Framework Settings

`framework-settings` ouvre en anglais les préférences du poste. La commande est fournie par la génération NixOS qui inclut ce dépôt. La lancer avec son compte habituel. La consultation, l’édition, Git et la construction se font sans sudo. Fermer la fenêtre ne déclenche aucune reconstruction.

```bash
framework-settings --read-only
framework-settings --section appearance
framework-settings --section bootloader
framework-settings --section neovim
framework-settings --section keybindings --app neovim
framework-settings --section keybindings --app sway
```

Dans Neovim, `:Settings` et `:Settings keybindings` ouvrent les deux pages de l’éditeur dans un terminal temporaire. Pour consulter, utiliser `:Settings!` ou `:Settings! keybindings`. Ces terminaux restent séparés d’une édition masquée. `:Shortcuts` décrit les touches de la session en cours. L’activation immédiate et le retour arrière sont désactivés dans le terminal intégré.

La commande choisit dans l’ordre `--repo /chemin/du/clone`, `FRAMEWORK_SETTINGS_REPO`, le chemin inscrit dans `/etc/framework/repository`, puis `~/framework_nix_config`. Si le clone a déménagé, indiquer son chemin et vérifier aussi l’import dans `/etc/nixos/configuration.nix`. Utiliser uniquement un clone de confiance. La construction évalue tout le code Nix du poste, y compris les changements locaux hors des préférences.

## Modifier un réglage

Par exemple, pour espacer les fenêtres, ouvrir **Desktop**, sélectionner **Inner gaps**, saisir `8` puis vérifier le résumé avec `F3` → **Changes and validation**. `F2` propose l’enregistrement. `F8` propose d’enregistrer et de construire sans toucher à la session. Pour déployer plus tard, choisir **Apply on next boot**.

| Navigation | Effet |
|---|---|
| Clic, flèches, `j` / `k`, `Tab`, `Entrée` | Naviguer, changer le focus, ouvrir une ligne. `Échap` quitte une saisie ou revient au volet latéral. |
| `/` ou `Ctrl+f`, puis `F4` | Chercher dans toutes les sections. Filtrer par application, catégorie, valeurs différentes des défauts ou options avancées. |
| `F3`, `F6` | Ouvrir les actions ou prévisualiser le thème et le fond. |
| `q` | Quitter. En cas de modifications, proposer de conserver un brouillon privé. |

Le détail compare la valeur choisie et sa valeur par défaut. `*` signale une modification non enregistrée, `+` un écart enregistré avec la génération active, `!` une remarque de validation. Sans instantané compatible, l’état actif est inconnu. Une fenêtre déjà ouverte peut conserver ses anciens réglages après un changement de génération. Les fichiers XDG personnels restent prioritaires sur les liens gérés.

**Profile differs** signale que le profil système pointe ailleurs que `/run/current-system`. **Profile** indique sa valeur pour le réglage choisi. Ouvrir **F3 → Changes and validation** pour actualiser les instantanés, vérifier la cible et comparer le brouillon. Une autre génération peut avoir les mêmes préférences. La sélection faite dans GRUB ou le firmware reste déterminante. L’absence de l’indication ne garantit rien si les liens sont indisponibles.

Un avertissement explique le risque et permet de continuer après relecture. Une erreur bloque l’enregistrement et le déploiement. **Reset one setting**, **Reset section** et **Reset all** présentent les différences avant de restaurer les défauts dans le brouillon. Dans les résultats de recherche, **Reset section** cible la section du réglage sélectionné. **Discard unsaved changes** revient aux préférences enregistrées. Aucun de ces choix ne lance une construction.

## Périmètre

Le [schéma](../settings/schema.json) contient 69 paramètres et 173 actions clavier, dont 153 modifiables et 20 en consultation. Certaines lignes dépendent de l’application, du thème ou du mode avancé.

| Section CLI | Réglages |
|---|---|
| `general` | Nom du poste, langue, clavier console et Sway, fuseau parmi les choix proposés. Vérifier la saisie du mot de passe avant de changer de disposition. |
| `appearance` | Image du bureau, verrou sur fond identique ou uni, police et taille du bureau, fond clair de Kitty. |
| `bootloader` | Thème, délai, résolution, système par défaut, nombre de générations affichées, texte Minegrub et disposition Particle. |
| `keybindings` | Sway, Kitty, Zellij, Bash/Readline et Neovim, y compris panneaux, LSP, débogage et Codex. [Édition et limites](shortcuts.md#framework-settings). |
| `neovim` | Transparence, numéros, guide, souris, indentation, annulation persistante, diagnostics et complétion initiaux, explorateur, indicateurs Git, dimensions des panneaux et aperçu de refactorisation. |
| `terminal` | Taille, opacité, marges et ligatures de Kitty, cadres et persistance Zellij, accueil Macchina, branche Git et historique Bash. |
| `desktop` | Bordures, intervalles, séparation, démarrage du terminal, disposition de Firefox, notifications et délai de verrouillage. Le verrou avant veille reste obligatoire. |
| `applications` | Feishin et son thème initial, Vimium, préférence claire des sites dans Firefox, btop. Un profil Feishin existant conserve ses choix. |
| `development` | Rust, Clang, outils Python, attachement LSP, Bear, Docker et Codex. GCC, Python et debugpy restent disponibles. Les shells de projet gardent leurs propres dépendances. |
| `system` | Collecte des chemins inutilisés, fréquence et déduplication. Les actions donnent accès aux versions installées, générations, révision Nixpkgs, journaux et opérations système. |

Les comptes, secrets, connexions Navidrome, profils du navigateur, partitions, règles de sécurité, services arbitraires, commandes de lancement de projet et la sélection libre de paquets restent hors du formulaire. Les palettes détaillées et les options internes des plugins restent dans leurs modules. **Sync pinned Nixpkgs channel** synchronise le canal racine `nixos` avec [la publication choisie](../nixpkgs-channel). Changer de publication reste une décision de maintenance distincte.

## Enregistrer, construire et publier

| Action | Conséquence après confirmation |
|---|---|
| **Save** | Écrit uniquement `settings/preferences.json` après validation. |
| **Build only** | Enregistre puis exécute `nixos-rebuild build` dans un répertoire temporaire. Vérifie le chemin du dépôt et l’instantané du résultat. |
| **Build & Apply** | Même construction, puis `sudo nixos-rebuild switch --store-path …` sur le résultat exact. Contrôle le profil système et `/run/current-system`. Cette action peut fermer Sway, Kitty, Zellij ou Neovim. |
| **Apply on next boot** | Même construction puis `sudo nixos-rebuild boot --store-path …`. Met à jour le profil et le menu de démarrage. La session en cours reste active. Aucun redémarrage automatique. |
| **Roll back the system** | Bascule immédiatement vers le profil précédent. Les préférences du clone restent en place. Vérifier les générations avant cette opération, surtout après un `boot`. |

Le point d’entrée habituel est `/etc/nixos/configuration.nix` quand il correspond au dépôt installé. Pour un autre clone, l’outil utilise son `configuration.nix` et son fichier matériel. Relire le chemin affiché avant confirmation. La demande sudo arrive après la construction, pour la seule opération privilégiée. Une action combinée effectue une construction. Une nouvelle demande séparée réévalue le dépôt et bénéficie du cache Nix.

Travailler avec un clone personnel. L’application vérifie le propriétaire, le type et les droits en écriture du répertoire, de `settings/`, de `configuration.nix` et de `settings/preferences.json`, y compris après authentification. Éviter les droits en écriture pour le groupe ou les autres. Ce contrôle ne certifie ni les modules importés ni les hooks Git. Relire le code Nix du dépôt et de son point d’entrée avant de lui accorder les privilèges du système. Ne jamais lancer l’interface avec sudo.

Après succès, relire le diff, corriger si besoin le titre de commit en anglais et confirmer **Commit and push**. Seul le fichier de préférences vérifié est accepté sur `main`. Le fichier doit avoir été propre à l’ouverture et ne pas avoir de changement déjà indexé. Les autres fichiers, même indexés, restent en place. Git utilise l’identité et les accès déjà configurés. Si le fichier était déjà modifié, le traiter séparément après examen.

Avant publication, vérifier les URL de `origin` en local. L’outil exige une adresse unique identique pour la lecture et l’envoi. Une adresse d’envoi distincte ou multiple nécessite de publier manuellement après vérification. Garder les identifiants hors des URL.

L’édition fonctionne hors ligne. Une construction peut avoir besoin de téléchargements. Un échec de publication conserve le commit local. **Retry pending push** vérifie que le commit est encore en tête et que `origin/main` correspond à son parent, ou reconnaît un envoi déjà reçu. Une divergence requiert une réconciliation manuelle. L’application n’effectue ni fusion, ni rebase, ni envoi forcé.

## Fonds et thèmes GRUB

`F6` affiche les informations de la sélection. Pour un thème du catalogue, confirmer l’ouverture de la capture amont dans Firefox. Le menu standard a un aperçu textuel. Pour un import, l’aperçu utilise l’image locale principale ou le texte du thème. La capture amont ne simule ni le firmware ni le texte personnalisé.

| Source et auteur | Version et licence annoncée | Adaptation ou contrainte |
|---|---|---|
| [Minimal GRUB Theme](https://www.gnome-look.org/p/2353413/) · aspy606 | 2026-03-29 · MIT | **Par défaut.** Fond noir, entrées grises et sélection blanche. |
| [Minegrub](https://github.com/Lxtharia/minegrub-theme) · Lxtharia | `913bb3bb` · MIT | Texte initial `I use NixOS btw!!`. Deux ou trois entrées, fond recadré. |
| [GRUB standard](https://www.gnu.org/software/grub/) · GNU | Nixpkgs · GPL-3.0+ | `standard` désactive le thème. Choix de secours. |
| [Blue Screen of Life](https://www.gnome-look.org/p/2370581/) · harishnkr | 1.1 · GPL-3.0 | Texte de taille fixe, 1080p conseillé. |
| [CRT TV](https://www.gnome-look.org/p/2327049/) · bulat-ch | v0.25.10.27 · GPL-3.0 | Variantes 1024×768, 1920×1080 et 2560×1440. |
| [Marathon Map Screen](https://www.gnome-look.org/p/2359563/) · Woysful | 1.0.0 · GPL-3.0 | 1600×900, 1920×1080 ou 2560×1440. Titres courts pour le menu étroit. |
| [Particle-circle](https://www.gnome-look.org/p/2272739/) · yeyushengfan258 | 2025-03-18 · GPL-3.0 | `sidebar` ou `window`, images 1080p, 2K et 4K. Un doublon de casse est écarté pour FAT. |
| [OldBIOS](https://www.gnome-look.org/p/2072033/) · blausht | v1.0 · BSD, variante non précisée | Sélecteur de 568 pixels, sans image de fond. Vérifier la licence avant redistribution. |
| [LainGrubTheme](https://www.gnome-look.org/p/2302085/) · uiriansan | 1.0.1 · GPL-3.0 | Conçu en 1080p. Ancrages relatifs pour les petits écrans. |
| [BGRT](https://www.gnome-look.org/p/2170197/) · logonoff | 2.0.1 · GPL-3.0 | Menu noir et icônes amont. Le logo ACPI propre à la machine de l’auteur ne fait pas partie des ressources. |

**Minimal GRUB Theme** (`minimal`) utilise directement les fichiers `theme.txt` et `custom.pf2` de l’archive. La fiche ne précise pas de numéro de version. Le catalogue indique sa date de mise à jour et fixe le SHA-256 du téléchargement. Aucun script d’installation du thème n’est exécuté. Le délai reste celui de NixOS. Si un autre thème est enregistré, réinitialiser **Bootloader → GRUB theme** pour retrouver le défaut.

Le [catalogue](../settings/themes.json) précise versions, archives, empreintes et aperçus. Nix ne récupère que la variante nécessaire. Pour les sources OpenDesktop à URL temporaire, il recherche le nom exact du fichier puis impose le SHA-256. Une suppression ou un changement du fichier fait échouer la construction. Le choix de variante suit la résolution demandée. Un mode de repli du firmware peut donc donner une géométrie différente. [UEFI, Windows et générations](migration.md#grub-windows-et-minegrub).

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
