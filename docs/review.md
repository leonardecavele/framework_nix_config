# Revue de fiabilité du 29 décembre 2026

Point de départ [594886f](https://github.com/leonardecavele/framework_nix_config/tree/594886f33e9c8cb471f9e1a89bdc604f5a6dfd81), NixOS `26.11.2320.ff8c1669a92f`. Les numéros ci-dessous désignent cette version, avant correction. Les fichiers Python de l’application se trouvent dans [framework_settings](../tools/framework-settings/framework_settings), les modules Neovim dans [lua/framework](../config/nvim/lua/framework).

La priorité a été donnée aux opérations qui peuvent laisser une session ouverte, viser la mauvaise cible ou masquer une panne. Aucun défaut critique établi. Aucun ajout de service, de dépendance, de raccourci ou de thème. La configuration matérielle, les choix d’IDE et les valeurs par défaut du dépôt restent inchangés.

## Défauts corrigés

| Priorité | Emplacement initial | Reproduction et correction |
|---|---|---|
| Haute | `modules/desktop.nix:59–69` | Après la fin de Sway, Bash reprenait la main sur TTY1. Le profil de connexion remplace maintenant le shell par Sway. Dans le test avec faux compositeur, même un arrêt en erreur termine la session. TTY2 garde son shell. |
| Haute | `backup_actions.py:128–132`, `backup.py:261–267,348–382` | Faire disparaître une source puis consulter son état recréait `~/Backup`. Seule la configuration SMB initiale peut le créer. Une copie refuse une source absente, redirigée ou hors du dossier personnel. La tâche automatique ne demande plus les secrets si l’état de swaylock est inconnu. |
| Haute | `backup_actions.py:120–125,189–228`, `backup.py:307–314` | Changer de destination pendant la saisie ou modifier la liste des instantanés après aperçu. L’opération compare le profil sous verrou et recalcule la sélection Restic avant tout retrait. |
| Haute | `operations.py:175–225`, `deployment.py:189–260` | Simuler un canal divergent ou modifier `nixpkgs-channel` pendant la confirmation. Framework Config compare la révision présentée, celle du dépôt et celle du résultat, puis revérifie avant d’utiliser les privilèges. Le retour arrière reste indépendant du fichier de version. |
| Haute | `generations.py:87–105,133–157` | Ajouter une entrée Linux avec un titre entre apostrophes après Windows. Le découpage la sautait. Une entrée ambiguë interrompt maintenant l’inventaire. La politique facultative vérifie aussi l’ESP déclarée et un éventuel `/boot` séparé. |
| Haute | `session.py:159–184`, `controls.py:230–240` | Sans arborescence, `lsblk` plaçait une partition montée à côté du disque. L’interface parcourt les enfants et revérifie le numéro de connexion du disque avant de lancer UDisks. Rebrancher un autre périphérique au même chemin invalide le choix. |
| Haute | `replace.lua:87–104`, `lsp.lua:30–40` | Renommer un tampon après une recherche ou l’éditer avant la réponse du serveur. L’éditeur refuse les résultats dont le chemin ou la ligne a changé, les redirections par lien et les réponses de renommage obsolètes. |
| Moyenne | `updates.py:114–140,264–314` | Une génération démarrée restait affichée à jour sans limite. Le bilan respecte désormais la validité de sept jours. Annuler l’authentification conserve le résultat vérifié pour un nouvel essai. |
| Moyenne | `displays.py:91–132,198–207` | Laisser expirer un aperçu, en lancer un second, puis répondre au premier. Le dialogue vérifie l’identité du minuteur et son état avant validation ou annulation. Un échec ne doit pas écraser un profil modifié en parallèle. |
| Moyenne | `hardware.py:213–230,287–310`, `deployment.py:325–327` | Simuler un blocage apparu pendant la confirmation d’hibernation. Les deux modes d’hibernation et le redémarrage après déploiement réutilisent les vérifications du menu d’alimentation. La veille attend le verrouillage. |
| Moyenne | `desktop.py:28–35`, `gtk_projects.py:96–102,201–205,282–338`, `gtk_settings.py:327–389` | L’interface déjà ouverte pouvait résoudre un chemin relatif dans le mauvais dossier, perdre une sélection pendant l’analyse ou envoyer un réglage audio après fermeture. Elle conserve le contexte de l’appelant et la sélection, annule les écritures différées et relance l’écoute audio au nouvel essai. |
| Moyenne | `web.lua:5–66`, `run.lua:131–143,183–190` | Imbriquer un dépôt dans un projet npm, ou interrompre une tâche qui se termine avec le code zéro. La recherche d’outils s’arrête au dépôt, ignore les scripts mal formés et ne lance plus le programme après annulation. |
| Basse | `modules/settings.nix:143–155` | Les imports GTK de construction tentaient d’utiliser un cache de polices non accessible. Le cache reste maintenant dans le répertoire temporaire de Nix. |

## Contrôles reproductibles

Dans le clone, avec la publication épinglée, lancer `bash tests/quality.sh` puis `bash tests/settings.sh`. Le premier vérifie le code Nix, shell, Python et Lua. Le second utilise des dossiers temporaires. Pour la partie graphique, utiliser une session GTK 4 isolée avec les dépendances de test. Après une construction sans activation, lancer `bash tests/fresh-install.sh ./result`. Voir aussi les [contrôles sur machine](verification.md).

Sur le banc, les suites internes ont utilisé les outils de la publication épinglée dans un environnement temporaire. Les tests de régression ont notamment reproduit les erreurs de cible USB, de source de sauvegarde, de confirmation d’écran, de version de Nixpkgs, d’entrée GRUB et de remplacement Neovim sur les anciennes implémentations.

| Vérification exécutée | Résultat |
|---|---|
| `tests/quality.sh --inside` et `git diff --check` | Réussis. Statix, deadnix, nixfmt, ShellCheck, shfmt, Luacheck, StyLua, Ruff et BasedPyright. |
| `tests/settings.sh --inside` sans affichage | Avant, 184 réussis et 1 ignoré. Après, 220 réussis et 3 ignorés, tous trois graphiques. |
| `tests/settings/test_gtk_updates.py` dans QEMU sous Sway | Les 3 tests graphiques ont réussi en 1024 × 768 puis en 800 × 600. Curseurs du panneau rapide, sélection du lanceur pendant l’analyse des projets, recherche et annulation de la mise à jour, reprise du brouillon et navigation compacte. Les opérations d’installation sont simulées. |
| `tests/settings-generated.sh` | Réussi sur une autre sélection d’options, dont les raccourcis et la désactivation de Feishin. |
| `nix-build tests/grub-themes.nix --no-out-link` | 20 combinaisons sur 9 thèmes graphiques. Ressources du catalogue, polices, références des images et collisions de casse vérifiées. Aucun accès au menu actif. |
| `tests/fresh-install.sh` sur le profil réduit | Réussi de bout en bout avec un dossier utilisateur vierge. Inclut migration de liens, lancement du shell, Macchina, réglages du verrou et du lecteur, exemples de développement et commandes Settings. |
| `tests/waybar.nix` puis `check-waybar` | Réussis sous Sway dans QEMU. Le test C vérifie le maintien des boutons, le réordonnancement, le badge, la souris, le clavier et la fermeture. Le banc minimal signale des avertissements d’accessibilité et de chargement d’icônes. |

Une seconde évaluation Nix des options effectives a confirmé les points suivants avec les préférences par défaut et le matériel fictif.

- **Accès** — pare-feu actif, listes générales de ports TCP et UDP autorisés vides, serveur SSH désactivé. Les groupes supplémentaires de `leona` sont `wheel` et `networkmanager`. Docker ne démarre pas au boot. Ces valeurs ne décrivent pas les sockets d’une machine en service.
- **Maintenance** — préparation périodique activée dans la session, `NoNewPrivileges` sur le service de préparation et `system.autoUpgrade.enable = false`. GC hebdomadaire sans option de suppression de générations. GRUB EFI garde une limite d’affichage de huit. L’ESP par défaut est `/boot`.
- **Portabilité** — aucune activation de l’invité VirtualBox ni de `WLR_RENDERER` dans les variables de session de ce profil. Le banc graphique utilise volontairement le rendu logiciel.
- **Traçabilité** — les deux lignes du fichier de version du résultat concordent avec `nixpkgs-channel`. Les empreintes SHA-256 des 99 fichiers du dépôt recensés dans `update-inputs.json` correspondent à celles du clone. La centième entrée est le matériel du banc, hors dépôt.

## Essais complémentaires

- **Panneaux Sway** — le premier essai de `tests/desktop-panels.py` a expiré après 60 s au premier affichage, malgré l’enregistrement D-Bus du service. Dans une nouvelle VM, une première fenêtre de réglages est apparue après 146,7 s de surveillance. Après fermeture de cette fenêtre de test, le script inchangé a validé le remplacement des panneaux, les vingt demandes successives et le masquage final. Ce résultat à chaud ne garantit pas la latence de la première ouverture.
- **Framework Update** — exécution directe de `candidate.check` sur le système construit dans une VM QEMU TCG hors ligne, avec le store monté en 9p. Premier passage à froid interrompu au délai de 60 s pour Neovim. La même commande Neovim a réussi en 0,53 s en natif. Après un lancement de chauffe dans un autre dossier personnel, les trois étapes sans modification des délais ont réussi dans la VM. Sway a pris 15,1 s, Zellij 12,6 s et Neovim 20,5 s. Aucune extrapolation à VirtualBox ou au Framework physique.
- **Sauvegardes** — dépôt temporaire avec Restic 0.20.0 et le transport local de rclone 1.76.0. Création, copie d’un fichier C, vérification intégrale, aperçu de conservation et restauration contrôlée octet par octet dans un dossier distinct. Les changements de profil et de sélection sont simulés. Aucune suppression d’archive.
- **Éditeur** — projets C, C++, Rust, Python avec et sans environnement virtuel, Go et Solid. Renommages multi-fichiers dans les quatre premiers langages, CTest, debugpy, Git et ripgrep réels. Prettier est remplacé par un exécutable témoin pour vérifier son chemin. GDB et rust-gdb résolvent les points d’arrêt. Le lancement C sous GDB a expiré, le banc refuse `ptrace`. Aucun résultat de débogage natif en direct déduit de ces essais.

## Coût mesuré

Les deux profils de mesure utilisent le même matériel x86_64 fictif, sans les cinq IDE JetBrains ni le manuel NixOS. Ce choix réduit le volume du banc uniquement. Le profil complet, incluant ces éléments, a été évalué avec `nix-build --dry-run`.

| Mesure | Avant | Après |
|---|---:|---:|
| Fermeture Nix du profil construit, en octets | 14 048 392 824 | 14 048 402 128 |
| Neovim, durée médiane du processus à chaud | 343 ms | 275 ms |
| Neovim, pic mémoire résident médian | 15,6 Mio | 15,6 Mio |

Un lancement de chauffe par profil puis 12 passages alternés par version, avec un dossier personnel dédié pour chacune, `nvim --headless -i NONE +qa!`, horloge monotone et `wait4`. L’intervalle observé est de 203 à 642 ms avant et de 163 à 1 109 ms après. Une répétition complète après la construction donne 277 et 123 ms de médiane et toujours 15,6 Mio des deux côtés. La charge du banc partagé varie trop pour conclure à un gain de vitesse. Cette mesure exclut les serveurs de langage et le rendu interactif. Les 9 304 octets supplémentaires de fermeture ne prédisent ni le téléchargement ni l’espace occupé avec plusieurs générations.

## Limites et suivi

- La rotation des générations reste désactivée par défaut. L’inventaire reconnaît le format généré par ce dépôt. Rejouer `tests/settings/test_generations.py` et examiner l’aperçu à chaque modification des titres ou du générateur GRUB. Une commande administrateur externe peut encore intervenir entre deux vérifications.
- Les garde-fous de publication concernent Framework Config. Les reconstructions manuelles restent indépendantes et peuvent émettre un avertissement Nixpkgs. Le clone et les imports matériels locaux restent des sources de confiance.
- Après décision de déployer, garder un accès sur TTY2 et contrôler la déconnexion réelle, le retour d’écran après 25 secondes, la veille, le réveil, le trousseau, le NAS SMB et un disque USB physique. Les tests simulent les transitions de systemd et les autorisations. Aucun essai sur le chargeur actif, Windows ou les générations du poste.
- Les deux grandes vues `ui.py` et `gtk_config.py` dépassent 700 lignes chacune. Garder les décisions système dans `Deployment` et leurs libellés de mise à jour dans `update_view.py`. Une nouvelle règle métier dans l’une des vues devrait être testée aussi dans l’autre.
- Le test GTK signale `get_allocation()` dans `gtk_projects.py:301` et, dans PyGObject, l’utilisation de la gestion des boucles `asyncio` en voie de retrait. Surveiller la sélection au clavier et les dialogues asynchrones lors de la prochaine montée de version de GTK ou Python. Aucun correctif local dans PyGObject.
- Le coût d’une modification Python se propage encore au rendu Nix et au wrapper de l’éditeur. Isoler ces dépendances seulement si ce coût devient gênant sur le Framework.
