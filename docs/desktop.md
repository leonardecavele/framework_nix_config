# Framework Desktop

## Essayer les gestes

Config conserve un brouillon par clone et mode d’ouverture. Rouvrir une fenêtre masquée sans brouillon recharge les changements enregistrés depuis le terminal. En cas de modification concurrente avec un brouillon, fermer en choisissant **Keep draft**, rouvrir le clone, puis comparer via **Actions → Recover draft**. Le bouton générique **Config** reprend la page ouverte. Un résultat **Overview** ou `--section overview` cible toujours la vue d’ensemble.

| Action | Accès |
|---|---|
| Menu | Logo Framework ou `Super+d`. Répéter pour fermer. **Search** accepte immédiatement un nom, des mots ou une partie de chemin. |
| Projet | `Super+p` ouvre **Projects**. `F3` ajoute un dossier et `F4` choisit son éditeur. Les racines, exceptions et environnements de projet restent locaux. |
| Naviguer | Flèches, Entrée, Tab, Maj+Tab et Échap. Clic droit, Menu ou Maj+F10 sur une application du lanceur pour modifier son épingle. |
| Épingler | Clic droit sur une application ouverte dans la barre → **Pin to taskbar**. Un autre clic droit propose **Unpin from taskbar**. Réordonner dans le lanceur ou **Config → Taskbar**. |
| Fenêtre | Bouton près des bureaux ou `Super+Maj+Espace` pour détacher et réintégrer. **Super + glisser gauche** déplace le flottant ou réorganise le pavage. **Super + glisser droit** redimensionne. |
| Terminal | `Super+Entrée` ouvre Kitty directement. `Super+t` masque ou rappelle la même fenêtre dédiée. |
| Fenêtres ouvertes | Survoler une icône ou appuyer sur `Super+Maj+d`, sélectionner une application ouverte puis appuyer sur Haut. Gauche et Droite changent de carte, Entrée l’active, Tab atteint aussi la croix, Échap ferme le sélecteur. |
| Bureau | Cliquer dans les 10 derniers pixels à droite de la barre. Cliquer à nouveau pour revenir au groupe précédent. |
| Horloge | Cliquer sur l’heure locale pour ouvrir **Calendar**. Les flèches changent le mois ou l’année. **Today** revient au jour courant. |
| Réglages rapides | `Super+i` ou clic sur le réseau, le volume ou la batterie. Molette sur le volume par pas de 5 %, clic central pour couper ou rétablir. |
| Session | **Power** dans le menu ou les contrôles rapides. Échap ferme d’abord le petit menu. Les options non disponibles expliquent le blocage au survol. |
| Settings et Config | Roue dentée à droite ou boutons du menu. `F1` relie les réglages de session et la configuration du dépôt. |
| Mise à jour | Chercher **Framework Updates** dans le lanceur ou ouvrir **Config → Updates**. [Préparation et confirmation](settings.md#framework-update). |

La barre réserve 52 pixels logiques par défaut. Les bureaux restent à gauche. **Search** se contracte en dessous de 1 100 px et devient une loupe sur les petites sorties. **More apps** donne accès à toutes les tâches lorsque les icônes débordent. L’horloge affiche par exemple `7:04 PM` puis `17/12/2026`, même avec une locale française. Wofi reste disponible pour le presse-papiers.

Les couleurs suivent la palette de Config. Sur Sway, le fond translucide reste lisible sans flou. Pour un rendu sans transitions sur une VM lente, désactiver **Desktop animations** dans **Config → Taskbar** (`appearance.motion`). Le réglage est déclaratif. Il prend effet avec la configuration construite et la nouvelle session. Les épingles s’appliquent immédiatement.

Dans Config, la recherche mène directement aux réglages et à **Framework Update**. Les lignes montrent la valeur sélectionnée, les unités et les changements en attente. Sur une fenêtre étroite, le bouton de navigation ouvre les sections à la place du contenu. Revenir avec `Échap`. Le brouillon reste disponible en changeant de page.

Un seul panneau principal est visible sur l’ensemble des sorties. Config masqué garde son brouillon en mémoire. Les commandes `--repo` et `--read-only` conservent leurs contextes distincts. Un dialogue sensible doit être terminé ou annulé avant de changer de panneau. Les fenêtres ordinaires, le terminal flottant et les TUI restent indépendants.

## Fenêtres et processus

Le premier Firefox rejoint la gauche du terminal principal si les deux sont les seuls voisins horizontaux de cet espace. Le marqueur du terminal empêche de rejouer le placement. **Config → Windows** regroupe les gestes, le placement, le pavage et les raccourcis. Les réglages de clavier restent modifiables dans **Shortcuts**. Un déplacement normal sans Super appartient à l’application.

- Sans trait, l’application est fermée. Un clic sur une épingle lance l’application. Un second clic rapproché est ignoré pendant le démarrage, au plus cinq secondes. Un petit trait marque une application ouverte et le trait long signale le focus. Une application sans fenêtre dans la zone de notification ne suffit pas à créer une tâche.
- Une seule fenêtre revient au premier plan sur son bureau. Si elle est déjà active, le clic conserve le focus. Le scratchpad de Sway a transformé une fenêtre pavée en flottant lors des essais. Cette barre laisse donc `Super+t` et les fenêtres déjà masquées tranquilles.
- Plusieurs fenêtres ouvrent un choix. Le survol affiche les mêmes cartes sans saisir le clavier. Waybar ne demande pas le focus clavier à Sway, d’où le sélecteur `Super+Maj+d`. La croix vise une seule fenêtre. Une carte périmée devient inactive. Sur les longues listes, défiler horizontalement ou utiliser le sélecteur clavier.
- Les cartes utilisent le titre, le bureau et la géométrie des fenêtres. Aucune capture d’écran ni copie du contenu. **Snap group** rappelle les voisins directs d’une division horizontale ou verticale encore intacte. Aucune reconstruction si le groupe a changé. Les flottants, onglets et groupes imbriqués ne sont pas fusionnés.
- Le bord droit visite un espace libre sur la sortie courante. Le retour reste disponible tant qu’on reste sur cet espace et que le service de bureau garde sa mémoire. Si la fenêtre a été fermée, le retour cherche une autre fenêtre du bureau d’origine.
- Une entrée XDG invisible ne devient pas une commande du lanceur. Pour une identité inconnue, choisir explicitement une entrée installée.
- **Close window** demande une fermeture normale au conteneur choisi. Avec plusieurs fenêtres, vérifier le titre et le bureau. Une application peut refuser ou rester en arrière-plan.
- **End task** peut faire perdre des modifications. Après confirmation, seules les fenêtres Wayland identifiées et les processus de l’utilisateur vérifiés sont concernés. L’action utilise des descripteurs de processus Linux. Une fenêtre partagée, un processus protégé ou une identité XWayland incertaine peut rendre cette action indisponible. **Force end** exige une deuxième confirmation. Aucun signal collectif.
- Les épingles et associations sont enregistrées immédiatement sous `$XDG_STATE_HOME/framework/taskbar.json` (par défaut `~/.local/state/framework/taskbar.json`). Ce fichier privé contient les identifiants, sans historique des titres. Un retour à une ancienne génération laisse ces préférences locales intactes.
- Le badge Discord dépend d’une émission locale compatible de `com.canonical.Unity.LauncherEntry.Update` pour `application://discord.desktop`, avec propriétaire du bus identifié. Le nombre suit le compteur visible de l’émetteur, plafonné visuellement à `9+`. Un point seul signale une urgence déclarée par Sway ou une demande d’attention. Aucun accès aux messages, aucun total calculé depuis les notifications. Sans signal attribuable à une fenêtre Discord native, aucun compteur Discord.

## Accès de secours

Si les épingles par défaut réapparaissent ou que la liste des projets devient indisponible, vérifier le chemin indiqué par la notification ou le lanceur. `taskbar.json` et `projects.json` se trouvent dans `${XDG_STATE_HOME:-$HOME/.local/state}/framework/`. Chacun est indépendant. En cas d’erreur, le bureau conserve le fichier intact et bloque les écritures concernées. Les applications et les réglages restent accessibles. Conserver une copie avant toute réparation. Après restauration d’un fichier valide, fermer et rouvrir le menu pour le relire, sans redémarrer la session.

Les commandes sans option choisissent GTK 4 sous Wayland et Textual en console. Les appels historiques avec paramètres restent en mode texte. Pour choisir explicitement une interface, utiliser par exemple

```bash
framework-settings --gui --page sound
framework-config --gui --section appearance --read-only
framework-config --tui --section keybindings --app sway
framework-settings --tui
```

`--repo /chemin/du/clone` précise le dépôt de Config. Depuis Neovim, `:Settings`, `:Settings!`, `:Settings keybindings` et `:Settings! keybindings` restent intégrés. `:Shortcuts` liste les raccourcis. Les outils comme `nmtui`, `bluetuith`, `wiremix` et `passwd` gardent leur propre terminal. Les pages [du quotidien](daily.md) et [des sauvegardes](backups.md) décrivent les opérations sensibles.

## Régler la lecture

Ouvrir **Config → Appearance**. Le préréglage Large correspond à Inter 13 pt, soit environ 17 pixels logiques. La taille Kitty est indépendante, 18 pt en Cascadia Mono. Le zoom de Kitty utilise `Ctrl+Maj+=`, `Ctrl+Maj+-`, puis `Ctrl+Maj+Retour arrière` pour revenir à la valeur de départ. Vérifier l’échelle avec `swaymsg -t get_outputs` avant de cumuler les zooms de VirtualBox, de Sway et du terminal.

- Le fond principal gris perle a une opacité de 0,78. Le flottant gris utilise 0,88 pour rester lisible sur une autre fenêtre. Régler à 0,84 pour mieux voir le décor sur un espace vide ou cocher **Dense floating background** pour garantir au moins 0,96. Seuls les fonds changent. La fenêtre mesure 86 % de la largeur et 82 % de la hauteur utile. Le bureau limite les coordonnées hors écran après un retrait de sortie.
- La densité est un choix fixe. Elle évite de surveiller les fenêtres ou d’ouvrir une commande distante Kitty. Masquer et rappeler le flottant conserve ses réglages et ses processus. Une nouvelle instance lit les nouvelles valeurs.
- **Edit colors** propose [Monochrome, Moss et Plum](../settings/palettes/interface.json). **Custom** accepte trois valeurs `#RRGGBB` et un sélecteur. L’aperçu reste dans Config. Corriger le contraste de Text et Surface avant d’appliquer. **Reset UI colors** rétablit uniquement les couleurs. **Discard** abandonne le brouillon après confirmation. Les anciens profils `mars-express`, `white` et `latte` restent disponibles.
- Avec un accent clair, les aplats gardent la couleur choisie. Le texte et les marques de focus utilisent des variantes assombries si nécessaire. Les valeurs d’opacité sont comparées en pourcentage. La saisie et le fichier de préférences gardent la fraction, par exemple `0.78` pour `78 %`.
- Le fond Mars Express, les fichiers locaux et les logos restent en couleur. Les couleurs de diagnostic, de code et de terminal restent fonctionnelles. Les boutons et panneaux GTK du dépôt ont un filet et une ombre réduite en arrière-plan. Sway standard ne dessine ni ombres globales ni coins arrondis sur les fenêtres tierces. Le bureau ne filtre ni les images ni la sortie vidéo.
- **Preview desktop defaults** présente les seuls écarts visuels avant de modifier le brouillon. Annuler laisse les choix intacts. La taille, l’opacité ou l’ancienne palette déjà enregistrées ne sont pas remplacées à la connexion.

## Enregistrer sans perdre une session

Utiliser `Ctrl+f`, la souris ou le clavier pour trouver un champ. `F1` relie les deux fenêtres. Dans Config, **Overview** compare la génération active, la cible au prochain démarrage et le clone. `F2` présente les conséquences avant confirmation. **Save only** écrit les préférences dans le clone. `F8` construit sans activation. Une préparation pour le prochain démarrage conserve la session en cours. Si la cible est invérifiable, limiter l’action à l’enregistrement. Consulter [le guide Config](settings.md) pour les journaux, les thèmes GRUB, l’historique, le retour arrière et la publication Git séparée.

Pour transférer les préférences entre deux installations, utiliser **F3 → Export portable preferences**, puis **Import preferences** sur l’autre clone. Les ressources personnelles restent à copier séparément.

Un brouillon privé conservé à la fermeture est récupérable avec **F3 → Recover draft**. En cas de conflit avec une autre instance, rouvrir le clone avant de comparer le brouillon. Ne pas lancer l’interface avec `sudo`. Seule l’opération confirmée peut demander l’authentification via le dialogue GTK de la distribution. En cas de refus, relire les journaux et la cible avant de réessayer depuis un terminal.

## JetBrains

Le réglage **Config → Editors** active une initialisation par produit et par version. Les commandes des IDE, le lanceur et le sélecteur de projets empruntent les mêmes lanceurs Nix. Fermer complètement WebStorm, puis le rouvrir depuis ces entrées. Le lanceur vérifie les métadonnées et le thème du produit installé, y compris pour un profil sombre existant. Il prépare **Islands Light**, le schéma **Light** et Cascadia Mono 18 pour le code et la console. L’option de détection automatique du thème est retirée du composant concerné. IdeaVim reste empaqueté avec chaque IDE autorisé. CLion reste soumis aux restrictions du dépôt.

La migration est ponctuelle. Un profil ouvert est différé et une version inconnue, un chemin personnalisé ou un format ambigu sont ignorés. Une modification ultérieure ou une synchronisation JetBrains peut changer le résultat. Fermer les IDE et choisir **Reapply light appearance** pour revoir la liste puis réappliquer les réglages vérifiés. Pour un profil non reconnu, utiliser **Settings → Appearance & Behavior → Appearance**, sélectionner un thème clair et désactiver la synchronisation avec le système. Contrôler ensuite **Editor → Color Scheme**, **Editor → Font** et **Editor → Color Scheme → Console Font**. Le zoom de l’interface et les préférences spécifiques au terminal intégré restent personnels.

Les fichiers modifiés sont limités à `laf.xml`, `colors.scheme.xml`, `editor-font.xml` et `console-font.xml` sous `$XDG_CONFIG_HOME/JetBrains/<produit-version>/options`. Les originaux sont privés dans `$XDG_STATE_HOME/framework/jetbrains/<produit-version>/before-…`. Sans surcharge XDG, les racines sont `~/.config` et `~/.local/state`. Pour annuler, fermer l’IDE, conserver une copie de l’état actuel et restaurer uniquement les XML présents dans la sauvegarde choisie. `created.json` énumère les fichiers qui n’existaient pas. Les mettre de côté après comparaison si nécessaire. Conserver le marqueur `initialized` pour éviter une nouvelle migration automatique. Un rollback NixOS ne réécrit pas le profil utilisateur.

GTK reçoit une préférence claire et Qt utilise Fusion. Firefox et les nouveaux profils Feishin ont des valeurs claires par défaut. Les préférences personnelles peuvent primer. Pour Discord, choisir le thème clair dans **User Settings → Appearance** si nécessaire. Le dépôt ne modifie aucun jeton de connexion ni les profils privés de ces applications.

## Diagnostiquer et essayer

Comparer `settings/preferences.json`, `/etc/framework/settings.json` et la configuration réellement chargée. Les liens personnels sont préservés lorsqu’ils pointent hors de la configuration gérée.

```bash
readlink -f "${XDG_CONFIG_HOME:-$HOME/.config}/kitty/kitty.conf"
readlink -f "${XDG_CONFIG_HOME:-$HOME/.config}/zellij/config.kdl"
grep -E '^(font_size|background|transparent_background_colors)' /etc/framework/kitty/kitty.conf
swaymsg -t get_outputs
systemctl --user status framework-waybar.service wallpaper.service
journalctl --user -b -u framework-waybar.service
wpctl status
```

Une seule unité Waybar suit `sway-session.target`. Un changement de sortie régénère sa liste dans `$XDG_RUNTIME_DIR`. Le mixeur écoute les événements Pulse de PipeWire uniquement lorsqu’il est affiché. Pour l’essai sur la VM, suivre [la procédure de vérification](desktop-verification.md).
