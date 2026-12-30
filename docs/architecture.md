# Architecture du poste

Un poste, un point d’entrée et une version stable de NixOS. Depuis [configuration.nix](../configuration.nix), suivre les imports jusqu’au réglage voulu. Le matériel reste dans `hardware-configuration.nix`, généré sur la machine et exclu de Git. Les [instructions de migration](migration.md) décrivent son emplacement et le raccordement à `/etc/nixos`.

## Qui définit quoi ?

| Chemin | Responsabilité et dépendances |
|---|---|
| `configuration.nix` | Imports, compte, groupes, réseau, pare-feu, locale, clavier console et version initiale du système. |
| `settings/`, `modules/preferences.nix` | Contrat typé, préférences suivies et catalogue. Lecture et contrôle des valeurs à l’évaluation Nix. |
| `modules/settings.nix` | Fournit `prefs`, les modèles rendus et le thème aux modules. Fournit les deux commandes, publie le chemin du clone et l’instantané de la génération. |
| `modules/grub-theme.nix`, `modules/theme-source.nix` | Sélection de la variante et récupération vérifiée à la construction. |
| `modules/boot.nix` | GRUB UEFI, entrée Windows conditionnelle sur la même partition EFI et menu des générations produit par NixOS. Dépend du montage EFI de la machine. |
| `modules/maintenance.nix` | Publication Nixpkgs, empreintes des sources déployées, versions suivies, préparation manuelle et hebdomadaire, conservation et collecte. |
| `modules/desktop.nix` | Démarrage de Sway sur TTY1, programmes graphiques, polkit, trousseau, PipeWire, énergie, polices, Firefox et valeur initiale du thème Feishin. |
| `modules/session.nix` | Fond choisi (Mars Express par défaut), démon awww, surveillance des sorties, inactivité et verrouillage. Utilise le paquet Sway et la cible de session fournis par NixOS. |
| `modules/config-files.nix` | Liste des fichiers natifs XDG et création des liens manquants avant Sway. Une entrée désigne à la fois la source et sa destination relative. |
| `migrations/rename-links.bash` | Migration réversible des liens de la génération antérieure au [renommage](migration.md#renommage-du-poste). La liste historique reste figée. Ajouter les nouveaux fichiers uniquement dans `modules/config-files.nix`. |
| `modules/terminal.nix` | Outils en ligne de commande et Bash. Nix substitue les chemins de Git et fzf dans `config/bash/interactive.bash`. |
| `modules/development.nix` | Git, compilateurs, outils Rust, sources de la bibliothèque standard et Docker à la demande. Les dépendances propres au projet restent dans son shell. |
| `modules/backup.nix` | Restic et rclone pour le profil SMB privé, échéance vérifiée dans la session Sway. |
| `modules/media.nix` | Écouteur de presse-papiers, annotation manuelle, enregistrement sur demande. |
| `modules/hardware.nix` | UPower, alertes batterie, fwupd et profils locaux Kanshi. |
| `modules/editors.nix` | IDE JetBrains sélectionnés, archive vérifiée d’IdeaVim et liste limitée de paquets non libres. |
| `modules/editor.nix` | Wrapper Neovim, plugins, parseurs, serveurs, formateurs, Codex et Python privé de debugpy. Dépend des outils de développement et du presse-papiers Wayland. |
| `examples/`, `tests/`, `docs/` | Projets minimaux et leurs shells, contrôles sur des copies jetables, guides et [résultats d’audit](framework-settings-audit.md). |

## Préférences et dépendances

[Framework Config](settings.md) édite le même [fichier](../settings/preferences.json) que lit Nix. Le [schéma](../settings/schema.json) porte type, défaut, contraintes et métadonnées. Le JSON versionné contient les écarts. Une installation neuve fonctionne avec un objet `values` vide. Le [catalogue GRUB](../settings/themes.json) appartient au dépôt. Une importation personnelle est adressée par son empreinte et sauvegardée séparément.

Dans [framework_settings](../tools/framework-settings/framework_settings), les dépendances vont des points d’entrée vers des composants indépendants des vues GTK et Textual.

| Composants | Responsabilité |
|---|---|
| `cli.py`, `desktop.py` | Choix explicite du mode et du contexte. GTK ne se charge que dans la branche graphique de la commande. |
| `gtk_desktop.py`, `workspace.py` | Une application sur le bus utilisateur garde les brouillons par clone, mode d’écriture et intégration dans l’éditeur. À la réouverture, `Config.needs_reload` compare la session au nouvel instantané et préserve tout brouillon. Un abonnement Sway et des lectures de l’arbre réconcilient placement, focus et groupes. |
| `applications.py`, `gtk_tasks.py`, `config/waybar/tasks.c` | Le catalogue XDG et les épingles sont séparés des fenêtres. L’action GIO `tasks` publie des instantanés sans titres. Le petit module GTK 3 de Waybar dessine les boutons et renvoie le geste, la sortie et la position à GTK 4. Il conserve chaque bouton par identifiant sur chaque sortie et applique le dernier état au prochain cycle de rendu. Le module est compilé avec l’en-tête du Waybar épinglé. |
| `gtk_previews.py`, `workspace.py` | Une surface GTK 4 Layer Shell sans focus pour le survol, un panneau standard pour le clavier. Le schéma représente les rectangles Sway. Une action revalide conteneur, PID, application et, pour un groupe, les voisins sur le même bureau. |
| `gtk_motion.py`, `motion.py` | Translation et opacité du contenu à taille constante. Le modèle temporel accepte une inversion en cours de route. Les callbacks s’arrêtent au repos. |
| `gtk_clock.py`, `clock.py` | L’action GIO `clock` est indépendante de `tasks`. Une source GLib commune vise la prochaine minute et se recale à la reprise ou au changement de fuseau. |
| `gtk_menu.py`, `gtk_colors.py` | Menus enfants, disponibilité via `hardware.py` et aperçu local via `palette.py`. |
| `gtk_window.py`, `gtk_settings.py`, `gtk_config.py`, `gtk_projects.py` | Boucle GLib, dialogues, navigation et vues. Les traitements longs rendent la main à GTK. `audio.py` utilise le serveur Pulse de PipeWire. La vue écoute les événements seulement pendant l’affichage du mixeur. |
| `daily.py`, `controls.py`, `session.py` | Pages Textual, actions partagées et appels bornés aux commandes natives. Les vues adaptent les dialogues de `prompts.py`. |
| `palette.py`, `render.py` | Rôles issus de `settings/palettes/`, paramètres du schéma et fichiers natifs générés. Employer `accent` pour un aplat, `onAccent` sur cet aplat, `accentText` sur les surfaces claires et `focus` pour une bordure active. Waybar lit les sorties via `config/sway/bar.sh`. L’abonnement Sway existant lui signale les changements. |
| `jetbrains.py` | Préparation locale des options d’apparence depuis les métadonnées des IDE installés. Seuls les lanceurs et la liste des paquets proviennent de Nix. |
| `local.py`, `project_ui.py`, `project_actions.py`, `projects.py` | État privé sous `$XDG_STATE_HOME/framework`, interface, détection et lancement séparés. `files.py` interroge GIO pour les associations XDG. |
| `backup_ui.py`, `backup_actions.py`, `backup.py` | Formulaires et décisions humaines séparés des opérations SMB, Restic et Secret Service. Le minuteur réutilise la même opération et le même verrou. |
| `hardware.py`, `displays.py` | Lecture des capacités, actions explicites et retour d’affichage indépendant du terminal. |
| `maintenance.py`, `generations.py` | Rapport sans écriture et inventaire vérifié du profil. `check_mounts` contrôle les montages de démarrage pour la rétention, les candidats et les opérations sur le système. Le service d’entretien appelle directement le code immuable du store en mode Python isolé. |
| `release.py`, `candidate.py` | Contrôle du lien officiel et de la progression dans la série. Construction isolée et tests sur les exécutables du résultat. |
| `updates.py`, `update_view.py` | Le premier vérifie le système et le résultat enregistré. Le second fournit à `gtk_updates.py` et `updates_ui.py` les titres, la recherche, l’action disponible et le motif d’un blocage. Les contrôles dans `candidate.py` et `operations.py` restent obligatoires même si la vue désactive une action. |
| `model.py`, `bindings.py`, `resources.py` | Lecture et migration du contrat, contrôle des valeurs et conflits, validation et copie des ressources. |
| `render.py`, `ideavim.py`, `themes.py` | Construction Nix avec Python et Pillow. Développent les marqueurs explicites des modèles ou sélectionnent les fichiers amont. Aucun accès à la session utilisateur. |
| `storage.py` | Une session possède l’instantané initial, les données enregistrées, le brouillon et deux instantanés distincts, système actif et profil de démarrage. Verrou du répertoire, comparaison du fichier et du contrat, écriture temporaire, synchronisation et remplacement atomique. |
| `plan.py` | Détermine le moment du déploiement à partir du brouillon, de la génération active, du profil suivant et du dernier essai. Aucun appel système. |
| `operations.py`, `vcs.py` | Commandes avec listes d’arguments, vérification du profil, journaux privés ou historique et publication Git limitée au fichier vérifié. |
| `cli.py`, `ui.py`, `register.py`, `settings.tcss` | Entrées, navigation, contenu des colonnes et styles du registre. Seule la couleur de fond déjà configurée dans Kitty laisse transparaître le bureau. |
| `dialogs.py`, `themes_ui.py`, `previews/` | Contrôles clavier et souris, sélecteur et miniatures locales. Le protocole graphique reçoit uniquement des PNG livrés avec le programme. |
| `deployment.py` | Relecture, confirmation de l’opération, résultat local puis proposition Git indépendante. Les commandes longues passent hors de la boucle d’affichage. |

Les paquets proviennent de Nixpkgs. Le rendu de construction partage la validation Python avec l’éditeur de préférences, sans importer Textual. La session peut déclencher une préparation sans ouvrir d’interface. Le répertoire XDG d’état garde les brouillons, journaux et la référence d’envoi en attente. Git conserve les anciennes préférences. La génération porte `/etc/framework/settings.json`, et `/etc/framework/repository` désigne le clone.

Un changement de génération ne demande aucune migration des préférences. `Session.refresh_active()` relit les deux cibles au lancement et lors de la comparaison ou d’une opération. Les changements de schéma passent par `Schema.load()` et la vérification Nix dans `preferences.nix`. Le rendu reste utilisable sans lancer l’interface. Les modèles versionnés, la sélection d’assets et les sources de Neovim entrent séparément dans le store.

### Mise à jour stable

Les deux vues passent par `Deployment`. La préparation part dans une unité utilisateur ponctuelle sans élévation de privilèges. Le minuteur ajoute uniquement les conditions de fréquence et d’alimentation. La lecture du panneau reste locale. Le verrou `operation.lock` du clone sérialise les constructions, les installations et le retour arrière de Framework Config. Les commandes externes restent indépendantes. Pour une reconstruction ordinaire, `Operations` conserve la révision présentée par `Deployment`, compare les deux versions de `etc/framework/release` du résultat et relit le fichier du dépôt avant activation.

`nix-build` évalue le point d’entrée habituel avec l’archive de la publication et une surcharge de `system.defaultChannel` limitée à cette évaluation. Le gestionnaire compare les empreintes de `/etc/framework/update-inputs.json` avec le clone, puis le manifeste de la génération candidate avec celui de la génération active. Cela couvre les sources Nix, le matériel, les scripts, les modèles natifs et les ressources du bureau. Les préférences et la version de Nixpkgs ont leurs propres contrôles. Les imports de `settings/local` restent hors inventaire. Le clone et le fichier matériel doivent rester de confiance.

Dans `modules/settings.nix`, `renderSource` et le générateur du thème importent uniquement leurs modules Python de construction. Le test d’import de l’application complète dépend de `system.checks`. Une modification de l’interface seule peut ainsi réutiliser les fichiers natifs, le wrapper Neovim et le thème GRUB. Si un générateur importe un nouveau module, l’ajouter à son appel à `builderSource`. Si le bureau utilise une nouvelle extension de fichier, vérifier aussi `sourceFiles` dans `modules/maintenance.nix`. Le [contrôle de stabilisation](stability.md) indique comment tester ces deux limites.

Le dossier privé du clone sous `$XDG_STATE_HOME/framework-settings` contient `update.json`, les journaux et le lien `candidate` qui protège le résultat de la collecte. Une réussite d’installation ou un échec de vérification libère cette racine de travail. Annuler la demande de mot de passe conserve le résultat et le reçu vérifié. Le reçu seul n’autorise aucune opération privilégiée. L’installation réévalue la cible, compare le chemin du store, rejoue les contrôles et vérifie les entrées après authentification. La commande privilégiée reçoit le chemin renvoyé par Nix. La publication éventuelle du fichier de version suit les protections Git des préférences.

### Étendre sans dupliquer les valeurs

- **Réglage** — Ajouter `section.nom` dans `schema.json` avec `title`, `type`, `default`, bornes ou choix. Utiliser `advanced` ou `when` si nécessaire. Lire `prefs."desktop.lock"` dans un module Nix, `@desktop.gaps@` dans un modèle déclaré ou `vim.g.framework_settings` en Lua. Ne jamais injecter une commande libre. Tester un écart au défaut dans le résultat natif.
- **Section** — Ajouter son identifiant anglais à `sections` et ses champs avec le même préfixe. Vérifier le libellé et l’icône dans `gtk_config.py` ainsi que le registre texte. Regrouper les actions clavier par `app`, `category` et `mode`. Pour un nouveau type ou une migration, faire évoluer ensemble le lecteur Nix, le modèle, le dialogue et les tests des versions acceptées et refusées.
- **Application** — Déclarer ses actions et leurs modes. Pour un vocabulaire différent, compléter `normalize`, `recorded`, `render` et les contextes de conflit dans `bindings.py`. Raccorder le modèle à `modules/settings.nix` et à son module de déploiement. Tester les alternatives et la suppression. Les raccourcis purement natifs portent `native`.
- **Thème GRUB** — Examiner la source et sa licence, vérifier les octets et le SHA-256, renseigner version, auteur, aperçu, notes et archive dans `themes.json`. Réutiliser la variante `default` si possible. Limiter les particularités d’arborescence à `themes.py` et la sélection à `grub-theme.nix`. Déposer une capture 1080p réduite à 540 pixels de large dans `previews/<identifiant>.png`. Tester le menu UEFI à deux et trois entrées, les générations et les modes réduits avant tout déploiement. Aucun script d’installation tiers.
- **Défaut ou contrainte** — Modifier le schéma et tester valeur omise, valeur explicite, bornes et erreur. Une préférence enregistrée égale à l’ancien défaut peut ne plus figurer dans le JSON. Pour un contrôle transversal, compléter `Schema.issues()` et vérifier le rendu avec `tests/settings-generated.sh`.
- **Fond** — Pour un usage personnel, importer une image et sauvegarder sa copie locale. Pour modifier le défaut public, contrôler les droits, la source et le hash dans `session.nix`, puis vérifier le rendu de `swaylock` et le chargement par `awww`.
- **Retrait** — Migrer les clés enregistrées avant de retirer le consommateur et la définition. Une clé inconnue doit échouer explicitement. Les [contrôles](verification.md#framework-settings) couvrent le contrat, le rendu et le profil.

## De Git à la session

Nix rend les modèles de `config/` et copie les fichiers statiques déclarés dans le store. La génération expose Sway dans `/etc/sway`, le fond sélectionné dans `/etc/wallpapers` et les fichiers natifs dans `/etc/framework`. Le wrapper de Neovim ajoute directement `config/nvim` à son chemin de chargement. Modifier le dépôt ne modifie pas une session en cours.

À la connexion, Bash migre les anciens liens gérés puis crée les liens absents sous `$XDG_CONFIG_HOME` ou `~/.config`. Il signale chaque cible différente et conserve les fichiers personnels, y compris les liens cassés. Un lien normal pointe vers `/etc/framework` et suit donc la génération active. Après retrait d’une application, vérifier les anciens liens avant toute suppression manuelle. Sur TTY1, `exec sway --config /etc/sway/config` conserve l’intégration à systemd et remplace le shell de connexion. Quitter Sway ou perdre le compositeur ne rend donc aucun shell authentifié. TTY2 reste une console ordinaire.

Sway inclut `/etc/sway/config.d/nixos.conf`, qui transmet l’environnement au gestionnaire utilisateur. La cible `sway-session.target` démarre le fond et `swayidle`. Le signal de disponibilité d’awww précède l’application du fond. Le script `watch-outputs.sh` écoute les changements d’écran jusqu’à la déconnexion et demande le même chargement. Le verrou manuel, le délai de dix minutes par défaut et la veille utilisent tous `swaylock.service`. Le verrou reste indépendant du processus qui observe l’inactivité. Pour diagnostiquer une panne, comparer `systemctl --user status` et `journalctl --user -b -u nom.service` avec les [contrôles de session](verification.md#fond-et-verrouillage).

## Processus et données locales

| Durée | Responsabilité |
|---|---|
| Session utilisateur | Un agent OpenSSH pour les clés choisies, trousseau GNOME pour les secrets. L’agent SSH GCR reste désactivé. |
| Session Sway | Un seul `wl-paste --watch` pour cliphist. Minuteurs `framework-backup` et `framework-battery`, plus `framework-update-weekly` si activé. Kanshi démarre uniquement si un profil a été confirmé. |
| À la demande | `framework-record`, Swappy, panneau quotidien, Wiremix, nmtui et Bluetuith. NetworkManager, BlueZ, PipeWire et WirePlumber restent propriétaires de leurs données. UDisks2 gère les supports, UPower la batterie et fwupd l’inventaire du firmware. |
| Politique système | `framework-retention` existe uniquement avec la politique hebdomadaire activée. La collecte Nix reste séparée. |

Le dossier `~/.local/state/framework` conserve par défaut les chemins et exceptions des projets, le profil SMB sans secrets, l’identité du dépôt, l’échéance et les dispositions d’écran. Le dossier `framework-settings` voisin conserve les brouillons et journaux de configuration. L’historique Atuin reste local au compte. Le verrou de sauvegarde, les alertes et l’historique du presse-papiers vivent dans `$XDG_RUNTIME_DIR`. Les services de session ne doivent pas écrire dans le clone. Le lien IdeaVim est traité séparément des liens XDG car le fichier se trouve à la racine du home.

## Neovim

Les noms suivants se trouvent dans `config/nvim/lua/framework/`. Le chargement commence dans `init.lua`.

| Point d’entrée | Flux et durée de vie |
|---|---|
| `keys.lua` | Applique les touches du schéma et les alias des touches de fonction transmis par Zellij. `:Settings` ouvre la même commande que le terminal. `terminal.lua` distingue les arguments de consultation et d’édition dans chaque onglet. |
| `init.lua`, `workspace.lua` | Apparence, recherches fzf-lua, commandes et raccourcis des panneaux. Les panneaux coûteux se chargent à l’ouverture. `shortcuts.lua` interroge les mappings actifs et complète les commandes natives et locales aux plugins. |
| `project.lua`, `buffers.lua` | La dernière fenêtre source et le dernier fichier appartiennent à l’onglet Vim. Les panneaux utilisent ce contexte. La barre représente les buffers de fichiers, indépendamment des onglets. |
| `tree.lua`, `terminal.lua` | Neo-tree délègue les opérations au plugin et les références aux serveurs compatibles. Le shell, Lazygit et Codex ont chacun un terminal par onglet et racine. Masquer conserve le processus. Sa sortie libère la référence. |
| `lsp.lua`, `actions.lua`, `review.lua` | Les serveurs proposent les transformations. Les éditions locales passent par un diff sur copie puis une nouvelle validation de tout le lot. La confirmation modifie les buffers. L’écriture reste explicite. |
| `replace.lua`, `codex.lua` | ripgrep alimente la liste quickfix. Codex lit le contexte enregistré. Les remplacements et le texte du registre choisi utilisent le même aperçu. Aucun accès en écriture supplémentaire pour le CLI. |
| `web.lua` | Lit les scripts du manifeste pour Run et recherche Prettier dans le projet à la demande du formatage. |
| `run.lua`, `debug.lua`, `python.lua` | Le premier traite les configurations de lancement et le processus Run. Le second configure DAP et ses panneaux. Tests, analyse et exécution Python utilisent le même choix d’interpréteur. |
| `tests.lua`, `ctest.lua` | Un lancement et un panneau de résultats par processus Neovim. Go, Cargo et pytest utilisent les conventions du projet. CTest fournit le catalogue, les cibles et les positions CMake. Une demande refusée conserve les résultats précédents. |

Le compte conserve ses profils, son trousseau, ses identités Git et Codex, ses sessions Zellij, son historique et ses caches. Le store est lisible par les utilisateurs locaux. Garder les secrets hors des sources et des expressions Nix. Les buffers, aperçus et processus cachés vivent jusqu’à leur fermeture. Le marqueur de bienvenue Macchina reste dans `$XDG_RUNTIME_DIR`. Revenir à une génération antérieure ne restaure aucune donnée personnelle.

## Modifier le poste

- **Langage** — Déclarer les outils communs dans `development.nix`, les composants d’édition dans `editor.nix` et activer le serveur dans `lsp.lua`. Ajouter un exemple uniquement si une intégration mérite un test. Utiliser le shell du projet pour ses bibliothèques. [Matrice des capacités](development.md#refactoriser-et-remplacer).
- **Commande ou plugin** — Partir de `:verbose nmap`, `:Shortcuts` ou de la commande concernée. Modifier le propriétaire du mapping. Pour retirer un panneau, supprimer son point d’entrée, son module dédié le cas échéant et son paquet si aucun autre usage ne subsiste. Contrôler les raccourcis de secours et [leur guide](shortcuts.md).
- **Application ou bureau** — Chercher son nom dans `modules/` et `config/`. Vérifier les associations, les raccourcis, les chemins XDG et la cible de session. Préserver la protection avant veille en remplaçant le compositeur.
- **Régression ou mise à jour** — Reproduire sur une copie minimale, ajouter une assertion qui échoue avant correction, exécuter `bash tests/quality.sh`, construire puis lancer `bash tests/fresh-install.sh ./result`. Comparer les versions du canal avant de changer Nixpkgs. Voir la [procédure](verification.md) avant de décider du déploiement.
