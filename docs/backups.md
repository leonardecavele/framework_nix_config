# Sauvegarder et restaurer

Un partage SMB existant suffit, avec un compte dédié autorisé à lire, créer, modifier et supprimer dans son seul dossier. Aucune installation sur le NAS. Un dépôt Git distant conserve les commits envoyés. Les instantanés Restic conservent aussi les fichiers sans commit et les versions disparues des dossiers choisis.

## Première fois sur le réseau privé

- Ouvrir `framework-settings → Backups → Connect NAS`. Le même profil est accessible sous **Accounts & Connections**. Saisir l’IPv4 privée du NAS, le compte dédié, le domaine éventuel et son mot de passe. Laisser **Share** vide pour demander la liste ou saisir son nom. Choisir un sous-dossier dédié tel que `framework/leona`.
- Vérifier le serveur et le profil NetworkManager, puis approuver uniquement sur le réseau privé connu. Le test écrit, relit et retire son propre petit fichier aléatoire. **Test & save** mémorise le profil sur ce poste et le secret dans le trousseau. Un échec pendant le test peut laisser ce seul fichier de contrôle sur le partage.
- Pour un dossier vide, choisir **Create encrypted backup**. Arrêter tout partage d’écran, enregistrement et journal de terminal. Recopier la clé affichée dans un gestionnaire accessible sans ce portable ou sur papier conservé en lieu sûr. Éviter le presse-papiers et les captures. La ressaisir pour vérifier la copie. Perdre toutes les copies de cette clé rend les archives inaccessibles.
- Pour un dépôt existant, choisir **Connect existing backup** et saisir la clé conservée. Comparer l’identifiant affiché à celui relevé lors de la création. Une erreur de connexion ne crée jamais de dépôt. Pour changer le mot de passe SMB, rouvrir **Connect NAS** et conserver la destination. Si un dépôt est associé, son identité doit encore correspondre avant de sauvegarder les nouveaux accès.
- Déposer un fichier dans `~/Backup`, accepter **Back up now**, puis tester **Browse snapshots & restore**. La restauration vérifiée écrit dans un nouveau `~/Restored-…`, avec le chemin d’origine sous ce dossier. Contrôler le contenu avant de remplacer quoi que ce soit. Après réinstallation, sélectionner de nouveau les dossiers supplémentaires avant la première copie.

## Ce qui est couvert

Le premier test SMB réussi lors de la configuration crée `~/Backup` s’il manque. Ensuite, **Status & covered folders** consulte seulement la sélection. Si le dossier disparaît, vérifier le montage ou restaurer les fichiers avant de relancer la copie. **Add folder** permet d’inclure un sous-dossier distinct du home. Les fichiers cachés sont inclus. Les liens symboliques sont archivés comme liens, les autres systèmes de fichiers sous une source sont exclus. Un dossier source absent ou redirigé bloque la copie. Retirer un dossier de la sélection ne supprime ni son contenu ni ses anciennes versions.

Le minuteur utilisateur vérifie l’échéance trois minutes après l’ouverture de Sway puis toutes les six heures. Une sauvegarde est due quatorze jours après la dernière copie entièrement réussie, ou dès la première connexion au dépôt. Une copie manuelle réussie repousse l’échéance. Un échec laisse la date précédente et une indication du dernier incident. La tâche automatique attend que `swaylock.service` soit explicitement inactif avant de demander les secrets. Réessayer après déverrouillage ou au retour sur le LAN. Un seul travail à la fois, avec délais réseau bornés et une limite de deux heures pour copie, restauration ou lecture complète. Pour une première copie volumineuse, vérifier la durée et les droits avant d’ajouter d’autres sources.

Le profil lie une IPv4 privée directement joignable à l’identifiant de connexion NetworkManager. Un autre profil, un routeur intermédiaire, une cible publique ou la boucle locale sont refusés. Cette vérification ne certifie pas l’identité physique du réseau. Utiliser uniquement son LAN de confiance. Restic chiffre et déduplique les archives. Rclone transporte les données par SMB sans montage local. Le masque réversible du mot de passe n’existe que dans l’environnement des processus du travail. Le trousseau Secret Service garde les deux secrets séparément. Comme tout processus du même compte, un programme malveillant dans la session peut accéder à des secrets déverrouillés.

**Check integrity** lit toutes les données. **Space used** mesure les objets du dépôt, indépendamment du quota. **Preview retention** calcule les versions à retirer après conservation des 12 dernières et de 12 mensuelles par groupe pour l’étiquette `framework`. Après confirmation, l’outil recalcule la liste avant le retrait. Si les identifiants ou le profil du NAS ont changé, relancer l’aperçu. Aucun `prune` automatique, donc la place occupée peut rester inchangée. **Forget local credentials** retire le profil et les deux entrées du trousseau local. Vérifier la clé de secours avant cette action. Le compte du NAS et ses archives restent intacts.

## Secours depuis Bash

Utiliser une machine fiable avec `restic` et `rclone` sur le LAN privé. Remplacer les valeurs d’exemple, vérifier la destination et désactiver tout enregistrement de terminal. Le sous-shell limite la durée de l’environnement. La saisie SMB reste masquée. Restic demande sa propre clé à chaque commande. N’inscrire aucune clé dans une ligne de commande.

```bash
(
  set -eu
  set +x
  umask 077
  export RCLONE_CONFIG=/dev/null RCLONE_CONFIG_NAS_TYPE=smb
  export RCLONE_CONFIG_NAS_HOST=192.168.1.10 RCLONE_CONFIG_NAS_USER=backup
  export RCLONE_CONFIG_NAS_DOMAIN=WORKGROUP
  read -rsp 'SMB password > ' smb
  printf '\n'
  RCLONE_CONFIG_NAS_PASS=$(printf '%s' "$smb" | rclone obscure -)
  export RCLONE_CONFIG_NAS_PASS
  unset smb
  repo='rclone:nas:Archives/framework/leona'
  restic --no-cache -r "$repo" cat config
  restic --no-cache -r "$repo" snapshots
  read -rp 'Snapshot ID > ' snapshot
  [[ "$snapshot" =~ ^[0-9a-f]{8,64}$ ]] || exit 1
  target=$(mktemp -d "$HOME/Restored-XXXXXXXX")
  printf 'Destination %s\n' "$target"
  restic --no-cache -r "$repo" restore "$snapshot" --target "$target" --verify
)
```

`cat config` permet de comparer l’identité du dépôt. `--no-cache` évite un cache persistant pendant le secours, `--verify` relit le résultat. Si l’identité diffère, interrompre avec `Ctrl+c`. Ne jamais initialiser un autre dépôt pour résoudre une erreur de mot de passe ou de réseau.

[Restic et rclone](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html) · [SMB](https://rclone.org/smb/) · [Masquage rclone](https://rclone.org/commands/rclone_obscure/) · [Secret Service](https://specifications.freedesktop.org/secret-service/latest/)
