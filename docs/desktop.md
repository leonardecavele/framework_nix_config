# Bureau Mars Express

À la connexion sur TTY1, Sway ouvre Kitty et la session Zellij `dev`. Le terminal occupe la zone de travail disponible, sans marge supplémentaire. La règle qui place Firefox à gauche reste en place. La barre du bas réserve 46 pixels logiques par défaut. Le plein écran reprend cet espace.

## Les entrées du bureau

| Action | Accès | Portée |
|---|---|---|
| Ouvrir les réglages rapides | `Super+i` ou clic sur une icône système à droite | Sortie active, volume, radios, écran, alimentation selon le matériel |
| Régler le volume | Molette sur le volume ou curseur du panneau | Par pas de 5 % dans la barre, limite à 100 %. Clic central pour couper ou rétablir le son |
| Ouvrir Settings | Roue dentée, Wofi ou `framework-settings` | Session et appareils, même sans clone |
| Ouvrir Config | Curseurs de la barre, Wofi ou `framework-config` | Préférences du clone. La page Appearance s’ouvre en premier |
| Rappeler le terminal flottant | `Super+t` | Conserve le shell, le dossier et les processus. Répéter pour le masquer quand il a le focus |
| Ouvrir un projet | `Super+p`, saisir un nom puis Entrée | `F3` ajoute un dossier. `F4` propose un éditeur pour cette fois ou pour ce projet |

La barre indique la fenêtre au premier plan par un trait sous son raccourci. Les espaces utilisés sont à gauche. Sur une petite sortie, les raccourcis centraux se réduisent avant les commandes essentielles. Un périphérique absent peut faire disparaître son indicateur. `Échap` ferme le panneau rapide, tout comme une deuxième invocation ou le passage du focus à une autre fenêtre. Un clic sur le fond seul ne transfère pas toujours le focus sous Sway.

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

- Le fond principal ivoire a une opacité de 0,78. Le flottant sauge utilise 0,90 pour rester lisible sur une autre fenêtre. Régler à 0,84 pour mieux voir le décor sur un espace vide ou cocher **Dense floating background** pour garantir au moins 0,96. Seuls les fonds changent. La fenêtre mesure 86 % de la largeur et 82 % de la hauteur utile. Sway la recentre lors d’un changement de sortie.
- La densité est un choix fixe. Elle évite de surveiller les fenêtres ou d’ouvrir une commande distante Kitty. Masquer et rappeler le flottant conserve ses réglages et ses processus. Une nouvelle instance lit les nouvelles valeurs.
- Le fond d’écran est indépendant de la [palette locale](../settings/palettes/mars-express.json). Modifier `accent` pour changer les rôles qui y font référence. Le générateur écrit les couleurs propres à chaque moteur. Les anciens choix `white` et `latte` restent disponibles. Atuin hérite des couleurs du terminal. Les couleurs explicites d’un programme tiers peuvent rester opaques.
- **Use Mars Express defaults** présente les seuls écarts visuels avant de modifier le brouillon. Annuler laisse les choix intacts. La taille, l’opacité ou l’ancienne palette déjà enregistrées ne sont pas remplacées à la connexion.

## Enregistrer sans perdre une session

Utiliser `Ctrl+f`, la souris ou le clavier pour trouver un champ. `F1` relie les deux fenêtres. Dans Config, **Overview** compare la génération active, la cible au prochain démarrage et le clone. `F2` présente les conséquences avant confirmation. **Save only** écrit les préférences dans le clone. `F8` construit sans activation. Une préparation pour le prochain démarrage conserve la session en cours. Si la cible est invérifiable, limiter l’action à l’enregistrement. Consulter [le guide Config](settings.md) pour les journaux, les thèmes GRUB, l’historique, le retour arrière et la publication Git séparée.

Pour transférer les préférences entre deux installations, utiliser **F3 → Export portable preferences**, puis **Import preferences** sur l’autre clone. Les ressources personnelles restent à copier séparément.

Un brouillon privé conservé à la fermeture est récupérable avec **F3 → Recover draft**. En cas de conflit avec une autre instance, rouvrir le clone avant de comparer le brouillon. Ne pas lancer l’interface avec `sudo`. Seule l’opération confirmée peut demander l’authentification via le dialogue GTK de la distribution. En cas de refus, relire les journaux et la cible avant de réessayer depuis un terminal.

## JetBrains

Le réglage **Config → Editors** active une initialisation par produit et par version. Les commandes des IDE, Wofi et le sélecteur de projets empruntent les mêmes lanceurs Nix. Fermer complètement WebStorm, puis le rouvrir depuis ces entrées. Le lanceur vérifie les métadonnées et le thème du produit installé, y compris pour un profil sombre existant. Il prépare **Islands Light**, le schéma **Light** et Cascadia Mono 18 pour le code et la console. L’option de détection automatique du thème est retirée du composant concerné. IdeaVim reste empaqueté avec chaque IDE autorisé. CLion reste soumis aux restrictions du dépôt.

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
