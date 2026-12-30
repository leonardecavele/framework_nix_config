# Le poste au quotidien

Sous Sway, la [barre inférieure](desktop.md) donne accès aux fenêtres GTK. Ouvrir `framework-settings` pour agir sur la session. En console, ou avec `--tui`, on retrouve les pages Textual. Le dépôt peut être hors ligne. `framework-config` édite les choix à reproduire à l’installation. `F1` relie les pages associées. Revenir avec `Échap`, choisir avec les flèches ou `j/k`, puis `Entrée` ou un clic. Dans un champ, taper normalement. Les confirmations s’ouvrent sur **Cancel**.

| Besoin | Parcours par défaut |
|---|---|
| Ouvrir un projet | `Super+p`, quelques lettres et `Entrée`. `F4` change l’éditeur une fois ou pour ce dossier. `F3` ajoute un dossier. **Roots** règle les racines locales. |
| Choisir une sortie audio | `Super+i` pour le volume. Ouvrir **Framework Settings → Sound** pour choisir la sortie, le micro et les niveaux des applications. **Advanced mixer** ouvre Wiremix. Les touches multimédias restent disponibles. |
| Reprendre un terminal | `Super+t` masque le terminal flottant ou le rappelle sur le bureau courant. Fermer le shell termine ses processus. `Super+Entrée` ouvre toujours une autre fenêtre. |
| Restaurer un texte ou une image | `Super+Maj+v`, chercher, valider, puis coller dans l’application cible. `Super+v` conserve la séparation verticale. |
| Modifier une préférence durable | `framework-config`, `/` pour chercher, `F2` pour examiner les effets. Voir [enregistrement, construction et activation](settings.md). |
| Mettre NixOS à jour | **Settings → Maintenance → Framework Update** ou **Config → Updates**. [Vérifier et préparer le prochain démarrage](settings.md#framework-update). |

Les combinaisons sont [modifiables](shortcuts.md). Les quatre nouvelles valeurs par défaut s’effacent devant une personnalisation Sway existante qui emploie la même touche. Les nouvelles rubriques héritent des valeurs du schéma sans réécriture du JSON.

## Session et connexions

Pour les écrans, ouvrir **Displays → Arrange screens & preview a profile**. **Only** permet de garder une seule sortie. La confirmation **Keep** vérifie les sorties, leur état et la disposition réellement affichée. Si un autre programme a changé la résolution, l’échelle ou la position, laisser expirer l’aperçu de 25 secondes et recommencer. Un changement de connectique peut provoquer une remise en service de toutes les sorties.

- `Super+i` affiche les états disponibles. `F5` les relit dans la fenêtre graphique. La TUI utilise `r`. Ouvrir **Power** dans la grille ou régler la luminosité si le matériel le permet. La VM peut n’avoir ni batterie, ni radio, ni rétroéclairage.
- **Wi-Fi & Ethernet** ouvre NetworkManager. Dans **Activate a connection**, choisir le réseau ou le déconnecter. Dans **Edit a connection**, sélectionner le profil, puis **Delete** et confirmer pour l’oublier. Pour Bluetooth, activer le contrôleur, rechercher à la demande puis appairer ou retirer dans Bluetuith. Son aide donne les touches de la version installée. Les accès restent chez NetworkManager et BlueZ.
- **Removable USB drives** propose le montage, le démontage puis l’éjection avec confirmation. Démonter toutes les partitions avant d’éjecter. Seuls les disques signalés amovibles et USB avec un numéro de connexion lisible (`DISK-SEQ`) sont éligibles. Si le disque a été rebranché ou le montage a changé, rouvrir le menu avant de confirmer. Un SSD USB signalé fixe peut donc manquer. Aucun montage automatique des disques internes.
- **Accounts & Connections** ouvre `passwd` pour le compte Linux, Feishin pour Navidrome et le [profil SMB](backups.md) pour le NAS. Dans Feishin, choisir **Add server → Navidrome** ou modifier le serveur existant. L’état de connexion et la déconnexion appartiennent à Feishin. `Super+m` rejoint le lecteur.
- Le trousseau **Login** se déverrouille normalement à la connexion avec le mot de passe Linux. Après un changement, se reconnecter. Si le trousseau conserve l’ancien mot de passe, utiliser l’application **Passwords and Keys** (`nix-shell -p seahorse --run seahorse` si nécessaire), déverrouiller **Login** avec l’ancien et choisir **Change Password**. Ne pas supprimer le trousseau. L’agent SSH de session démarre sans clé choisie par cette configuration. `ssh-add -l` permet de le contrôler.

## Fichiers et confidentialité

```bash
open "cours du jour.pdf"
open -- -notes.txt
open .
open https://nixos.org
gio mime application/pdf
```

`open` accepte une seule cible depuis une session graphique, y compris dans un terminal intégré. Les fichiers exécutables, lanceurs, types binaires inconnus et liens hors HTTP(S) sont refusés. Les chemins relatifs sont résolus avant l’appel de GIO. Dans **Applications → Default apps**, consulter la règle effective du type indiqué, choisir une application ou **Reset**. Les associations personnelles XDG priment sur la règle système. Pour un autre type de la famille, interroger `gio mime` avec son nom MIME exact.

| Type | Gestionnaire initial |
|---|---|
| PDF | Zathura |
| Images prises en charge | imv |
| Audio et vidéo | mpv |
| HTML, HTTP et HTTPS | Firefox |
| Dossiers | Yazi dans un terminal |
| Texte et code | Neovim |

**Clipboard & capture** permet de supprimer un élément, purger l’historique, annoter une sélection avec Swappy ou contrôler l’enregistrement de l’écran actif. Le fichier MKV sans son est annoncé dans `~/Videos/Recordings`. Revenir dans **Screen recording** pour voir l’état et arrêter. Les captures Grim existantes sont conservées.

L’historique cliphist est limité à 100 éléments dans `$XDG_RUNTIME_DIR`. Un seul écouteur est lié à la session Sway. Les contenus marqués sensibles sont ignorés quand le protocole transmet cette indication. Une application peut l’omettre. Éviter de copier un secret. Purger l’historique ne vide pas nécessairement le presse-papiers courant, que `wl-copy --clear` permet d’effacer séparément.

`trash-put -- "mon fichier"` envoie un fichier à la corbeille. `trash-list` liste son contenu et `trash-restore` propose la restauration depuis le répertoire concerné. Aucun vidage automatique. `rm` garde son comportement habituel.

## Historique et environnements

`Ctrl+r` ouvre Atuin local. `Ctrl+t` et `Alt+c` gardent fzf. Aucune inscription ou importation de l’historique Bash. Les filtres de secrets et l’espace en tête réduisent les enregistrements accidentels. Utiliser un dialogue dédié pour un mot de passe. Désactiver Atuin dans **Terminal**, appliquer et rouvrir Bash pour revenir à fzf. Les historiques existants restent sur disque.

Les règles de lancement et d’autorisation des projets figurent dans [Développement](development.md). Pour une batterie, un écran ou la veille, passer par **Hardware & power** et la [validation physique](migration.md#validation-sur-le-framework). Pour les contrôles du système et le secours TTY, voir [Maintenance](settings.md#maintenance-et-retour-arrière).
