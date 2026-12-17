# Vérification de Framework Desktop V4

Campagne du 16 décembre 2026 à partir de `8809f4c` sur `main`. NixOS `26.11.2320.ff8c1669a92f`. Les préférences versionnées ne contenaient aucune dérogation. Le poste de l’utilisateur, ses chemins XDG et sa génération active ne sont pas accessibles depuis ce laboratoire.

## Ce qui a changé

| Point vérifié | Avant | Avec la V4 |
|---|---|---|
| Panneaux | Deux fenêtres indépendantes visibles en même temps dans le test de départ | Une application GTK par bus de session, un seul panneau principal, confirmations protégées et conservation du brouillon de Config |
| Applications | Raccourcis statiques | Groupe GTK3 chargé par Waybar, catalogue XDG et événements Sway partagés avec le lanceur GTK4. Épingles privées et réversibles |
| Couleurs | Mars Express par défaut, choix explicites historiques possibles | Monochrome par défaut. Moss, Plum, Custom et lecture des anciens profils. Les images et logos restent intacts |
| Gestes | Placement initial et raccourci terminal | Détachement et retour au pavage par `Super+Maj+Espace` ou depuis la barre. Placement initial de Firefox limité au duo horizontal avec le terminal principal |
| Commandes de session | Contrôles dans les réglages | Même menu Power depuis les deux entrées. L’utilisation du système reste conditionnée à la vérification des capacités et des inhibiteurs |

Pour relire les changements, commencer par `17f2a6a` pour l’exclusivité des panneaux et le ciblage Sway, puis `f221a0a` pour les palettes. `0642ebd` porte le modèle des applications et les contrôles de sécurité. `a2c0832` relie Waybar et GTK. `48d2b24` et `000bbcb` ajoutent les tests. `b72da5a` garde le verrou de lancement de Kitty en cas de réponse tardive de Sway.

Les treize vues du fichier HTML de référence ont été exercées hors ligne sous Firefox avec des interactions programmées. Les captures livrées séparément proviennent des clients de la session de test. L’essai des interactions dans la maquette ne valide aucune action système.

## Tests exécutés

- Avant modification, 117 tests de Settings et contrôles de qualité réussis. Une assertion historique a d’abord échoué avec le changement du défaut. Elle vérifie maintenant le nouveau défaut et un test séparé conserve la couverture de l’ancien choix explicite.
- Après modification, 134 tests réussis, dont 17 nouveaux cas. Le test d’arrêt réel lance deux enfants jetables homonymes. Les refus d’autorisation, changements de PID, signaux tardifs, inhibiteurs et réponses aux actions de session sont simulés. Aucune suspension ni extinction de la machine.
- `bash tests/quality.sh --inside` avec les outils temporaires de la sélection Nix. Statix, deadnix, nixfmt, ShellCheck, shfmt, Luacheck, StyLua, Ruff et basedpyright ont réussi. L’analyse des types interrompue par manque de mémoire a été relancée seule avec un plafond de mémoire Node. Aucun assouplissement des règles.
- `bash tests/settings-generated.sh` a validé le rendu alternatif, les conflits et le rejet des valeurs invalides. Les tests de palette vérifient les composantes avant composition. La comparaison des fichiers du store contrôle les ressources originales. Le rendu coloré du fond ne doit pas servir de référence de gris.
- `bash tests/fresh-install.sh "$system"` sur la construction sans IDE avec un HOME temporaire, y compris les validations de Neovim, des commandes Settings, des projets de test et de la protection des tampons modifiés. Le rendu Textual de Config en 80 × 24 a été exporté par le pilote de test. La dernière rangée de commandes est à la ligne 24.

## Mesures et portée

Les laboratoires utilisent un compte jetable, Sway sur sorties virtuelles, un bus de session, des paquets du système construit et un noyau dans QEMU TCG sans réseau. Les services utiles sont démarrés explicitement dans un démarrage minimal. Pas de test du gestionnaire de connexion, du démarrage UEFI ou de la session systemd complète dans cette campagne. Les délais sous émulation logicielle et partage du store en 9p ne prédisent pas ceux du Framework.

- Sur la première version de travail à 1440 × 900, le menu de mpv lancé hors de la barre passe de **Pin to taskbar** à **Unpin from taskbar**. Échap dans **End task** laisse deux processus de test vivants. Après confirmation, seul le PID indiqué disparaît. L’autre reste actif. La proposition de forçage est apparue pendant une sortie lente. Aucun forçage validé. La version suivante attend trois secondes et invalide le menu si la cible disparaît.
- Dans **Appearance**, les clics sur les préréglages et la saisie de `#235E8D` au clavier ont produit un aperçu Custom. Un clic sur le logo, puis le rappel de Config, retrouve le même brouillon. La capture montre l’aperçu local. Elle ne démontre pas une activation des couleurs sur tout le poste.
- Les fenêtres de la première séquence ont émis les événements de fermeture avant la création suivante. Une série de commandes synchrones a dépassé le délai D-Bus sous forte contention. Le répartiteur final regroupe les demandes arrivant dans un intervalle de 25 ms.

- Deuxième session, construction sans IDE. Les dix activations Gio ont été envoyées en 74 ms. Une seule création de fenêtre dans la trace Sway. Le premier événement de création arrive 12,7 s après le début du lot, le focus 0,2 s plus tard. Il s’agit du premier affichage du lanceur sous émulation. La saisie virtuelle de `sound` trouve **Sound** sans recliquer. Échap ferme le panneau. `sway -C` accepte la configuration générée.
- Après fermeture, entre 175,36 et 193,66 secondes de disponibilité de la VM, les compteurs utilisateur et noyau de `/proc/PID/stat` à 100 Hz progressent de 1 tick pour le processus GTK, 41 pour Waybar et 0 pour l’abonnement Sway. Sur cet intervalle de 18,30 s, cela représente environ 0,05 %, 2,24 % et moins d’un tick d’un seul cœur. Les mémoires résidentes respectives de 113,6 Mio, 73,3 Mio et 2,2 Mio incluent les pages partagées. Ce relevé court ne constitue pas un profil de consommation sur batterie.
- Le fond de 2360 × 1336 conserve l’empreinte SHA-256 `5b666055a586663c5d3f1b5f1f09364081d0ecf855ed66ac3908357f25578694`. Un PNG de chaque icône Firefox, Kitty et Discord est identique octet par octet entre les deux constructions sans IDE. Un rendu du profil Custom avec l’accent `#235E8D` retrouve cette valeur dans Kitty, Sway, Mako, Waybar et Wofi et le triplet `35 94 141` dans Zellij.

- Troisième session, sortie de 1024 × 768 et barre de 54 px. Le lanceur mesure 680 × 632, les commandes basses sont visibles et **More apps** remplace les épingles excédentaires. La première capture le montre encore centré verticalement. Le placement s’effectue après le premier événement Sway et peut être tardif sous charge. L’absence de batterie ne produit pas de pourcentage fictif.
- Le test d’intégration `tests/desktop-panels.py` a réussi dans cette session avec le Python et les dépendances GI du lanceur Nix. Les événements réels confirment la fermeture de Settings avant l’ouverture du lanceur et le dernier appui referme ce dernier. La rafale est transmise par Gio sur une seule sortie. La série de dix commandes shell synchrones sur deux sorties n’a pas été validée.
- La fenêtre principale Kitty occupe 1024 × 714. Le terminal flottant est centré en (72, 64), de taille 880 × 585. Un changement de focus fait passer le même conteneur 9 d’actif à inactif. Sous forte charge, un appel IPC après le lancement de Kitty a expiré. Le nouveau test a d’abord échoué en reproduisant ce cas, puis a réussi en conservant le verrou pendant une nouvelle tentative. La vérification avant lancement reste obligatoire. La correction est postérieure aux captures.

- Quatrième session, profil final sans IDE. Sway utilise une sortie 1440 × 960 à 125 % (1152 × 768 logiques) et une sortie 900 × 740. Waybar annonce une barre de 54 px sur chacune. Le panneau **Quick settings** s’ouvre sur la seconde sortie, à 14 px de son bord droit et à 12 px au-dessus de la barre. Après Échap et la désactivation de cette sortie par IPC, la génération de la barre et son rechargement ont été déclenchés dans le laboratoire. La barre restante reprend la largeur de 1152 px. Ce test ne valide pas le déclenchement automatique par systemd lors d’un débranchement physique.
- Deux fenêtres de test mpv passent du pavage à la disposition libre. Le clavier virtuel envoie `Super+Maj+Espace` pour détacher la seconde. L’IPC règle les géométries et inverse le focus entre les deux fenêtres flottantes sans modifier leurs coordonnées. La première est réintégrée par IPC, la seconde avec le même raccourci. Chacune retrouve ses 576 × 714 px. Le geste de glissement physique reste à vérifier.
- Une fois les lecteurs répartis entre les bureaux 1 et 3, l’action Gio ouvre le menu contextuel. Fin et Entrée ouvrent **Close one window**. Un clic virtuel sur le lecteur du bureau 1 ferme seulement le conteneur 7. Le conteneur 8 reste sur le bureau 3 avec son image. Il passe ensuite en plein écran sans barre et en ressort par IPC.

- Sur le bureau 2 vide, `Super+T` lance Kitty. Le conteneur 14 apparaît d’abord à 644 × 404 en cours d’initialisation puis atteint 990 × 585 en (81, 64), centré dans les 1152 × 714 px disponibles. La première image sous émulation ne suffit donc pas pour mesurer la taille finale.

### Construction Nix

Le laboratoire utilise une description matérielle temporaire, la sélection de paquets du dépôt et le canal épinglé. `nix-instantiate '<nixpkgs/nixos>' -A system` et la simulation de réalisation Nix ont réussi pour les préférences standard. Les trois archives manquantes de GoLand, PyCharm et RustRover représentent à elles seules 4,17 Go avant extraction et construction pour environ 5,7 Gio disponibles. Le profil complet n’a pas été réalisé.

| Système | Taille avant V4 en octets | Taille V4 en octets |
|---|---:|---:|
| Sans les quatre IDE JetBrains | 14 083 029 016 | 14 083 121 480 |
| Avec WebStorm et IdeaVim | 17 831 369 912 | 17 831 462 384 |

Les différences sont respectivement de 92 464 et 92 472 octets, soit environ 90 Kio. Les tailles de référence proviennent de la campagne archivée ci-dessous. La première copie de construction désactive les quatre IDE dans les préférences de test. La seconde réactive uniquement WebStorm. Après des interruptions pour manque de mémoire, les deux variantes ont été réalisées séparément en limitant la mémoire du ramasse-miettes de l’évaluateur Nix. La commande de réalisation est `nix-store --realise -j1`, sans activation. Aucun changement de canal ni de préférences versionnées.


## Limites de la campagne

- Le composant GTK3 réel a reçu six états Discord simulés sur un bus distinct. Il affiche, dans l’ordre, aucun badge, `1`, `9`, `9+`, aucun badge et un point. La rangée supérieure est réservée au test. Elle ne fait pas partie du système installé. L’émission de `com.canonical.Unity.LauncherEntry.Update` par Discord connecté n’est pas établie. La correspondance exige une fenêtre native et un émetteur vérifiable. Sous XWayland ou sans signal fiable, le compteur reste absent.
- Sway standard ne dessine pas d’ombre globale sur les clients. Seules les surfaces GTK du projet maîtrisent leurs ombres et leurs arrondis. Aucun flou imposé. L’opacité du flottant est réglable, avec une option dense. Elle ne change pas automatiquement suivant la fenêtre derrière.
- Les essais en laboratoire n’ont pas validé la première connexion VirtualBox, les écrans du Framework, la sortie physique PipeWire, le Wi-Fi, Bluetooth, les contrôles de batterie, le débranchement à chaud ni le menu Power sur deux écrans. Les parcours sensibles de sauvegarde et d’application utilisent les doubles de test de la suite. Il reste à tester le refus de fermeture par une application réelle, une connexion complète avec les épingles et l’application des couleurs après redémarrage. Aucun accès NAS, arrêt forcé, changement de chargeur ni écriture de génération sur le poste.
- Pas de capture WebStorm connecté ni de vidéo de transition. Neovim dans Kitty a signalé un délai lors de la détection du fond sous émulation. L’essai qui cumulait deux terminaux, Neovim et une autre instance de Waybar pour les badges a été interrompu en raison de la forte latence. Les vérifications suivantes ont été séparées.

## Essai dans une VM et retour arrière

Dans un clone de test, se placer à la racine sur `main`. Pour reprendre les commits depuis le fichier joint si la branche est à `8809f4c`, utiliser `git fetch /chemin/framework-desktop-v4.bundle main`, vérifier `git log --oneline HEAD..FETCH_HEAD` et les changements avec `git diff HEAD FETCH_HEAD`. Une fois le clone propre et les changements examinés, `git merge --ff-only FETCH_HEAD` refuse de créer une fusion en cas de divergence.

Vérifier le canal avec `cat nixpkgs-channel` et le guide [de vérification](verification.md). Ces commandes construisent le système et le contrôlent sans le sélectionner pour le prochain démarrage.

```bash
bash tests/quality.sh
bash tests/settings.sh
bash tests/settings-generated.sh
sudo nixos-rebuild build -I nixos-config="$PWD/configuration.nix"
bash tests/fresh-install.sh ./result
```

Conserver la configuration matérielle locale et la génération fonctionnelle. Une construction seule n’installe ni le bureau ni les unités de session. Pour l’essai interactif, utiliser une VM jetable après décision explicite d’y activer la génération, puis une nouvelle connexion TTY. Ne pas remplacer un profil Zellij ouvert pour tester la première connexion.

- Vérifier le [parcours de prise en main](desktop.md#essayer-les-gestes). Ouvrir Settings, cliquer sur le logo, taper `sound`, passer à Projects et aux commandes rapides. Dans Config, modifier l’accent, rappeler le lanceur, revenir dans Config puis utiliser **Discard**. Vérifier `git status --short` et l’absence d’enregistrement involontaire.
- Pour rejouer la séquence, partir sans panneau. Pour la vérification manuelle, dans un second terminal de la VM, observer les événements ci-dessous. La trace ne conserve pas les titres. Chaque `close` du panneau doit précéder le prochain `new`. Distinguer les confirmations modales du panneau principal. Vérifier aussi les surfaces à l’écran, notamment les menus enfants GTK et le résultat final, qui doivent correspondre à la dernière commande.

```bash
swaymsg -mrt subscribe '["window"]' |
  jq -rc --unbuffered 'select(.container.app_id=="framework-panel") |
    select(.change=="new" or .change=="close") | [now,.change,.container.id]'
```

Le scénario automatique [desktop-panels.py](../tests/desktop-panels.py) nécessite une session Sway de test déjà ouverte, sans panneau ni confirmation en cours. Il ouvre Settings, envoie dix demandes sur le bus de session, puis ferme la recherche en répétant la dernière demande. Ne pas interagir avec la VM durant la séquence.

```bash
nix-shell -p gobject-introspection glib 'python3.withPackages (ps: [ ps.pygobject3 ])' \
  --run 'python3 tests/desktop-panels.py'
```

- Épingler une fenêtre de test, changer de bureau, vérifier son rappel et l’ordre après reconnexion. Vérifier le menu à plusieurs fenêtres et le refus d’une fermeture normale avec un document de test non enregistré. Ne jamais utiliser un processus personnel pour essayer **End task**.
- Contrôler `swaymsg -t get_outputs`, `systemctl --user status framework-waybar.service`, les tailles, les changements de focus et le menu **Power** sur chaque sortie. Une absence de données doit rester visible comme telle. Pour le diagnostic, utiliser `journalctl --user -b -u framework-waybar.service`.
- Sans activation, aucune restauration du système n’est nécessaire. Après activation volontaire dans la VM, choisir l’ancienne génération depuis **NixOS — Previous generations** ou **Previous** dans GRUB, ou utiliser `sudo nixos-rebuild switch --rollback` dans cette VM puis se reconnecter. La génération n’annule ni les changements Git ni les fichiers personnels. Réexaminer les préférences avant une reconstruction. Le fichier privé des épingles peut rester en place sans effet sur l’ancienne barre.


## Archive de la campagne antérieure au bureau V4

Campagne du 16 décembre 2026 sur `main`, depuis `0b2760a`. Publication `26.11.2320.ff8c1669a92f`. Aucune activation sur le poste ni publication. La galerie hors ligne livrée séparément regroupe 20 captures PNG de la campagne. Les empreintes des fichiers intégrés ont été vérifiées. Le test JavaScript de navigation simule le DOM et les touches fléchées.

### Repères dans les commits

| Commits | Changement |
|---|---|
| `8312814`, `7cbe35f`, `12ae1b4` | Palette et tailles, contraste des onglets Zellij et de la syntaxe Neovim |
| `6fceefc`, `98be252` | Opérations communes à GTK et Textual, export et détection de conflits entre brouillons |
| `bfa63b6`, `bf6bcf9`, `21b9d70` | Fenêtres GTK, projets, barre par sortie, ancrage et seuil d’alerte de batterie |
| `1c6e391` | Initialisation réversible des préférences JetBrains |
| `5ab8f00` | Schémas du sélecteur de fichiers GTK et test de construction |

### Ce qui a été exécuté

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

### Construction et mesures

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

### Parcours observés

- À 1440 × 900, le terminal utilise 1440 × 854. `Super+t` montre un flottant de 1238 × 700 en (101, 77). Le même identifiant Zellij, le répertoire et la sortie de `pwd` restent présents après masquage et rappel au-dessus du code puis sur un espace vide. Les lignes derrière le flottant restent légèrement visibles à 0,90. **Dense floating background** renforce la séparation.
- Le panneau rapide a d’abord attendu le focus du clavier virtuel. Après correction il apparaît en (941, 377), soit 14 px à droite et 12 px au-dessus de la barre. En 1920 × 1280 à 125 %, il apparaît en (1037, 501) dans 1536 × 978 utiles. Un second écran à 900 × 700 a reçu la barre réduite. Sur cette seconde sortie, après correction, Sway situe le panneau en (1841, 177), dans une zone de 900 × 654 démarrant en (1440, 0). Le second appel l’a fermé. Le retrait de la sortie a rendu le focus à Settings. Un clic sur l’horloge et l’utilisation rapprochée de `Super+i` ont donné une seule fenêtre et un seul abonnement audio. Avec un clavier Wayland maintenu pendant le test, un clic sur le projet C derrière le panneau l’a fermé, a ouvert Kitty et a libéré l’abonnement audio. Sans clavier Wayland permanent, une perte de focus n’a pas toujours suffi pour fermer le panneau. Dans un essai chargé, le délai de placement a également expiré, laissant le panneau centré avec une possibilité de réessayer les requêtes audio. Utiliser `Échap` ou répéter la commande si nécessaire.
- Souris et clavier virtuels sous Wayland. Le curseur rapide modifie la sortie PipeWire de 46 à 71 %, une modification externe à 51 % est visible dans le panneau. Le curseur de Settings atteint 60 % et la molette de la barre 65 %, confirmés par `pactl get-sink-volume @DEFAULT_SINK@`. Ces périphériques sont virtuels. Settings a affiché la sortie, le micro et le volume d’un flux silencieux distinct en démarrant depuis le dossier personnel, avec `FRAMEWORK_SETTINGS_REPO=/no/clone`. Le premier essai chargé avec plusieurs flux a fait expirer une requête. Le traitement séparé des groupes est couvert par le test du mixeur. La lecture audible et les touches matérielles restent à contrôler.
- `Super+p`, recherche initiale, projet C et choix ponctuel ou mémorisé par `F4`. La recherche `projects/C` et la touche Entrée ont enregistré le dossier parmi les récents et lancé `kitty --directory /home/leona/projects/C zellij attach --create project-… -- nvim .`. Sur la dernière image Nix, le lancement à la souris a aussi été suivi jusqu’à l’éditeur. Les processus Neovim ont `/home/leona/projects/C` comme répertoire courant. Le panneau de fichiers affiche `main.c`, confirmé par capture et par `zellij -s <session> action dump-screen` vers un fichier. Sur ce processeur émulé, le premier affichage complet a pris plus d’une minute. Sur l’autre bureau, `:Settings!` a bien ouvert l’interface de secours dans Neovim.
- Au départ, `F3` fermait le sélecteur dans une session sans portail. La sortie d’erreur indiquait une absence totale de schémas GSettings. Les deux lanceurs ajoutent les répertoires de GTK et du bureau à `XDG_DATA_DIRS`. La construction vérifie maintenant le schéma `org.gtk.gtk4.Settings.FileChooser`. Le lanceur Nix reconstruit a ouvert **Choose directory** sans configuration préalable du compte. `Échap` a ramené le focus sur la recherche dans le même processus.
- À 1024 × 768, Config mesure 992 × 692. La sélection de la taille Kitty, la saisie de 20 à la place de 18, `F2` puis l’annulation ont laissé le fichier de préférences intact. La revue a aussi signalé les IDE du clone absents de la génération d’essai. Un premier passage sans lien de profil limitait correctement la revue à **Save only**. La consultation des raccourcis, le catalogue GRUB et la fermeture avec brouillon ont été affichés. L’assistant GTK de demande de mot de passe s’est ouvert sans terminal puis a été fermé sans saisie, code 255. La chaîne complète avec le vrai sudo de la VM n’a pas été exécutée.
- Dans Settings sans clone, un clic sur **Status & covered folders** a montré le dossier du compte de test, son absence de dépôt et de profil SMB. `Échap` a ramené à la page Backups.
- Aucun envoi vers un NAS, changement matériel, suppression de génération, redémarrage du poste ou écriture dans le chargeur actif. Les échecs d’application et les sauvegardes sont testés avec des doublures et des fichiers jetables. Tous les parcours n’ont pas été répétés avec les deux modes de saisie. Une lecture du statut ne valide pas une restauration.

### Essai dans VirtualBox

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
