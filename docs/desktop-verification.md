# Vérification du bureau Mars Express

Campagne du 16 décembre 2026 sur `main`, depuis `0b2760a`. Publication `26.11.2320.ff8c1669a92f`. Aucune activation sur le poste ni publication. La galerie hors ligne livrée séparément regroupe 20 captures PNG de la campagne. Les empreintes des fichiers intégrés ont été vérifiées. Le test JavaScript de navigation simule le DOM et les touches fléchées.

## Repères dans les commits

| Commits | Changement |
|---|---|
| `8312814`, `7cbe35f`, `12ae1b4` | Palette et tailles, contraste des onglets Zellij et de la syntaxe Neovim |
| `6fceefc`, `98be252` | Opérations communes à GTK et Textual, export et détection de conflits entre brouillons |
| `bfa63b6`, `bf6bcf9`, `21b9d70` | Fenêtres GTK, projets, barre par sortie, ancrage et seuil d’alerte de batterie |
| `1c6e391` | Initialisation réversible des préférences JetBrains |
| `5ab8f00` | Schémas du sélecteur de fichiers GTK et test de construction |

## Ce qui a été exécuté

| Contrôle | Résultat et portée |
|---|---|
| Référence et tests finaux | 109 tests de Settings dans la suite existante. 117 après ajouts, dont les anciennes valeurs explicites, la palette alternative, les modes d’entrée, la relecture du brouillon, le mixeur partiellement disponible et le placement de la fenêtre. |
| `bash tests/quality.sh` | Analyse Nix, shell, Lua et Python, mise en forme et vérification des types. Exécution de la branche `--inside` avec les outils Nix temporaires, sans installation persistante. |
| `bash tests/settings-generated.sh` | Rendu Nix avec préférences alternatives, contrôle de Zellij et rejet de configurations invalides, conflits et liens de préférences. |
| `bash tests/fresh-install.sh <système>` | Profil sans IDE et HOME jetable. Liens personnels, accueil Bash, configuration du verrouillage et du lecteur, Neovim, commandes Settings, projets C, C++, Rust, Python, Go et Solid. Le premier essai a exposé une recherche de palette dans `/nix/settings`. Le lanceur fournit désormais le chemin du store. |
| Interfaces et sécurité | Les tests Textual couvrent le fonctionnement sans clone, un refus d’authentification, une génération déjà prévue, un échec partiel, les conflits d’écriture, les secrets et une sauvegarde incomplète simulée. Essai additionnel à 80 × 24 avec ouverture du sélecteur GRUB en lecture seule. La dernière rangée de commandes est à la ligne 24. |
| Kit de bureau | Kitty 0.51.1 a lu les deux fichiers générés, 18 pt, trois couleurs de cellule, opacités 0,78 et 0,90. Les raccourcis chargés contiennent bien les pas de 2 pt et la réinitialisation. Vérifier la taille physique et le zoom sur le clavier réel. |
| WebStorm | WebStorm 2026.3.0.1 et IdeaVim empaquetés. Contrôle du lanceur et de `Exec=webstorm`, des métadonnées et ressources du produit. Le sérialiseur Java du produit a été interrogé hors écran pour le thème et les polices. Migration de profils temporaires vierge et sombre, report sous verrou, sauvegarde privée et vérification des dates des quatre fichiers au second passage. Tests de refus sur XML inconnu, lien et version simulée ultérieure. |

La simulation des profils utilise la distribution réelle et des données créées pour le test. Aucune session interactive WebStorm, licence ou synchronisation utilisateur n’a été ouverte. Le rendu des IDE, des dialogues et des terminaux intégrés reste à valider. PyCharm, GoLand et RustRover figurent dans l’évaluation standard. Leurs profils réels n’ont pas été testés. Aucun contournement de la restriction de CLion.

## Construction et mesures

Nix a évalué le système avec le matériel fictif du laboratoire. Les constructions ont été réalisées dans un store temporaire avec `nix-instantiate '<nixpkgs/nixos>' -A system` puis `nix-store --realise -j1` sur la dérivation obtenue. La variante sans IDE désactive uniquement les cases d’installation JetBrains dans la copie de test. La variante WebStorm réactive ce produit. Les préférences du dépôt gardent leurs valeurs d’origine. Le laboratoire ajoute un contournement pour le générateur de documentation NixOS qui fonctionne ici sans traitement parallèle. Cette adaptation reste hors dépôt. La configuration complète a été instanciée et planifiée avec `--dry-run` (41 dérivations à construire). Les autres archives et produits décompressés ne tiennent pas dans l’espace restant. Ce profil complet n’a donc pas été construit.

| Fermeture Nix | Octets NAR des chemins distincts |
|---|---:|
| Référence, sans IDE | 14 006 456 616 |
| Bureau, sans IDE | 14 083 029 016 |
| Bureau avec WebStorm et IdeaVim | 17 831 369 912 |

Pour reproduire, utiliser `nix-store -qR ./result | xargs nix-store -q --size | awk '{n+=$1} END{printf "%.0f\n", n}'`. La différence à périmètre égal est d’environ 73,0 Mio. Cette somme ne mesure ni les téléchargements ni l’espace après déduplication.

Pour refaire la variante réduite sur une copie de travail jetable, régler `editors.pycharm`, `editors.goland`, `editors.rustrover` et `editors.webstorm` sur `false` dans le champ `values` de `settings/preferences.json`. Garder le réglage de CLion désactivé. Pour la seconde variante, passer seulement `editors.webstorm` à `true`. Ne pas publier ces écarts de laboratoire.

Les captures proviennent de vrais clients dans Sway 1.12 sur sorties Wayland virtuelles. Quatre passages utilisent le noyau et les paquets du système construit dans QEMU TCG, 1 ou 2 processeurs émulés, réseau débranché, pixman et rendu logiciel. L’initialisation minimale lance explicitement Sway, le fond, Waybar et PipeWire. La copie du clone et le compte sont jetables. Les captures documentent les versions successives. Lors de la préparation du dernier essai, le répertoire temporaire d’export n’était pas accessible au compte invité. L’essai a été relancé avec un dossier réservé au laboratoire. Une VM NixOS complète a également démarré sous systemd. Le premier lancement de la barre y a rencontré un délai IPC. La préparation refuse maintenant une liste de sorties vide et l’unité réessaie sur échec. La vérification de l’unité produite avec `systemd-analyze --user verify --man=no --generators=no` a réussi. La reconnexion complète avec cette version de l’unité reste à valider.

- Pendant 20,15 secondes de repos, le même processus Waybar est resté à 223 ticks utilisateur et 74 noyau à 100 Hz, avec 74 028 Kio résidents et 21 threads. Aucun tick supplémentaire observable sur cet intervalle. Un seul PID après plusieurs rechargements et le retrait d’une sortie. Le rechargement du laboratoire utilise la préparation réelle et `SIGUSR2` manuellement. Pour refaire la mesure, lire les champs 14 et 15 de `/proc/<pid>/stat`, puis `VmRSS` et `Threads` dans `/proc/<pid>/status`. Comparer à nouveau après une période inactive avec `getconf CLK_TCK` pour la fréquence. Aucun nouveau service permanent de thème ou de mixage.
- Du lancement à l’événement `window::new` de Sway, environ 12,1 s pour Config à 1024 × 768, 16,3 s pour Projets et 16,5 s pour le panneau rapide à 1440 × 900. Mesures unitaires avec un horodatage avant la commande puis une souscription IPC. Le premier affichage ne garantit pas la fin des requêtes matérielles. Ces délais comprennent l’émulation et les accès 9p. Ils ne prédisent pas ceux de VirtualBox ou du Framework.
- Le premier passage a aussi produit des délais IPC, des demandes de détection de fond Neovim sans réponse et des messages de portail dans l’environnement minimal. Le deuxième écran a révélé une interruption du placement. Le code retente désormais brièvement la lecture du rectangle de travail. Ne pas désactiver globalement les détections du terminal pour ce cas émulé.

## Parcours observés

- À 1440 × 900, le terminal utilise 1440 × 854. `Super+t` montre un flottant de 1238 × 700 en (101, 77). Le même identifiant Zellij, le répertoire et la sortie de `pwd` restent présents après masquage et rappel au-dessus du code puis sur un espace vide. Les lignes derrière le flottant restent légèrement visibles à 0,90. **Dense floating background** renforce la séparation.
- Le panneau rapide a d’abord attendu le focus du clavier virtuel. Après correction il apparaît en (941, 377), soit 14 px à droite et 12 px au-dessus de la barre. En 1920 × 1280 à 125 %, il apparaît en (1037, 501) dans 1536 × 978 utiles. Un second écran à 900 × 700 a reçu la barre réduite. Sur cette seconde sortie, après correction, Sway situe le panneau en (1841, 177), dans une zone de 900 × 654 démarrant en (1440, 0). Le second appel l’a fermé. Le retrait de la sortie a rendu le focus à Settings. Un clic sur l’horloge et l’utilisation rapprochée de `Super+i` ont donné une seule fenêtre et un seul abonnement audio. Avec un clavier Wayland maintenu pendant le test, un clic sur le projet C derrière le panneau l’a fermé, a ouvert Kitty et a libéré l’abonnement audio. Sans clavier Wayland permanent, une perte de focus n’a pas toujours suffi pour fermer le panneau. Dans un essai chargé, le délai de placement a également expiré, laissant le panneau centré avec une possibilité de réessayer les requêtes audio. Utiliser `Échap` ou répéter la commande si nécessaire.
- Souris et clavier virtuels sous Wayland. Le curseur rapide modifie la sortie PipeWire de 46 à 71 %, une modification externe à 51 % est visible dans le panneau. Le curseur de Settings atteint 60 % et la molette de la barre 65 %, confirmés par `pactl get-sink-volume @DEFAULT_SINK@`. Ces périphériques sont virtuels. Settings a affiché la sortie, le micro et le volume d’un flux silencieux distinct en démarrant depuis le dossier personnel, avec `FRAMEWORK_SETTINGS_REPO=/no/clone`. Le premier essai chargé avec plusieurs flux a fait expirer une requête. Le traitement séparé des groupes est couvert par le test du mixeur. La lecture audible et les touches matérielles restent à contrôler.
- `Super+p`, recherche initiale, projet C et choix ponctuel ou mémorisé par `F4`. La recherche `projects/C` et la touche Entrée ont enregistré le dossier parmi les récents et lancé `kitty --directory /home/leona/projects/C zellij attach --create project-… -- nvim .`. Sur la dernière image Nix, le lancement à la souris a aussi été suivi jusqu’à l’éditeur. Les processus Neovim ont `/home/leona/projects/C` comme répertoire courant. Le panneau de fichiers affiche `main.c`, confirmé par capture et par `zellij -s <session> action dump-screen` vers un fichier. Sur ce processeur émulé, le premier affichage complet a pris plus d’une minute. Sur l’autre bureau, `:Settings!` a bien ouvert l’interface de secours dans Neovim.
- Au départ, `F3` fermait le sélecteur dans une session sans portail. La sortie d’erreur indiquait une absence totale de schémas GSettings. Les deux lanceurs ajoutent les répertoires de GTK et du bureau à `XDG_DATA_DIRS`. La construction vérifie maintenant le schéma `org.gtk.gtk4.Settings.FileChooser`. Le lanceur Nix reconstruit a ouvert **Choose directory** sans configuration préalable du compte. `Échap` a ramené le focus sur la recherche dans le même processus.
- À 1024 × 768, Config mesure 992 × 692. La sélection de la taille Kitty, la saisie de 20 à la place de 18, `F2` puis l’annulation ont laissé le fichier de préférences intact. La revue a aussi signalé les IDE du clone absents de la génération d’essai. Un premier passage sans lien de profil limitait correctement la revue à **Save only**. La consultation des raccourcis, le catalogue GRUB et la fermeture avec brouillon ont été affichés. L’assistant GTK de demande de mot de passe s’est ouvert sans terminal puis a été fermé sans saisie, code 255. La chaîne complète avec le vrai sudo de la VM n’a pas été exécutée.
- Dans Settings sans clone, un clic sur **Status & covered folders** a montré le dossier du compte de test, son absence de dépôt et de profil SMB. `Échap` a ramené à la page Backups.
- Aucun envoi vers un NAS, changement matériel, suppression de génération, redémarrage du poste ou écriture dans le chargeur actif. Les échecs d’application et les sauvegardes sont testés avec des doublures et des fichiers jetables. Tous les parcours n’ont pas été répétés avec les deux modes de saisie. Une lecture du statut ne valide pas une restauration.

## Essai dans VirtualBox

Depuis un clone de confiance sur `main`, conserver le fichier matériel local, le canal épinglé et les anciennes générations. Si les commits sont fournis en bundle, utiliser un clone propre contenant `0b2760a`. Vérifier la branche et le contenu du bundle avant de l’intégrer. La fusion en avance rapide refuse un historique divergent.

```bash
git status -sb
git bundle verify /chemin/framework-desktop.bundle
git fetch /chemin/framework-desktop.bundle main
git diff --stat HEAD FETCH_HEAD
git merge --ff-only FETCH_HEAD
```

Pour une simple vérification sans activer ni programmer de génération, lancer les commandes suivantes à la racine du clone avec le fichier matériel de cette VM. `build` prépare `result`. Exécuter les tests avec le compte ordinaire.

```bash
cat nixpkgs-channel
sudo nixos-rebuild build -I nixos-config="$PWD/configuration.nix"
bash tests/fresh-install.sh ./result
bash tests/settings.sh
bash tests/settings-generated.sh
bash tests/quality.sh
```

Un build seul ne remplace ni `/etc` ni la session existante. Pour tester ensuite la génération, décider séparément de la programmer en suivant le [guide d’installation](../README.md). Fermer les documents importants avant le changement de session. Après ouverture de TTY1, vérifier les points suivants.

- Comparer `swaymsg -t get_outputs` et `swaymsg -t get_workspaces`. Recharger Sway puis débrancher et rebrancher un écran. Vérifier `systemctl --user status framework-waybar.service`, une barre par écran et le retour du clavier après `Super+i`, `Échap` et un clic sur une autre fenêtre. Tester `Super+t` sur deux bureaux, le plein écran et le verrouillage.
- Faire jouer un morceau connu. Changer la sortie, le volume d’une application, la sourdine et le niveau au clavier puis à la souris. Comparer à `wpctl status`. Sur le Framework, contrôler micro, luminosité, Bluetooth, charge et batterie. Une VM ne peut pas valider ces périphériques.
- Refaire la sélection d’un projet avec un fichier `.envrc` non approuvé. Vérifier le refus avant toute exécution. Ouvrir `:Settings!`, `:Settings keybindings` et la vue de secours depuis un TTY. Dans Config, modifier un réglage puis annuler `F2`. Tester le refus d’autorisation uniquement dans une VM jetable. Vérifier les profils IDE fermés avant l’essai décrit dans [JetBrains](desktop.md#jetbrains).
- Pour revenir au système antérieur, sélectionner sa génération dans **NixOS — Previous generations** de GRUB. Garder les générations pendant l’essai. L’historique de Config et les copies locales des IDE restaurent séparément les préférences utilisateur. Un retour de génération ne restaure ni les données privées ni le clone.
