# Stabilisation du 29 décembre 2026

Suite de la [revue générale](review.md). Les lignes du tableau renvoient à [36faafe](https://github.com/leonardecavele/framework_nix_config/tree/36faafeaa9094b9f544de5c028b2fc12af7b4111). Les chemins Python sont relatifs à [framework_settings](../tools/framework-settings/framework_settings). Le poste conserve ses préférences, raccourcis et services.

## Défauts et protections

| Priorité | Avant | Reproduction et correction |
|---|---|---|
| Haute | `updates.py:86–139,249–294`, `storage.py:143–154` | Préparer une mise à jour, laisser la fenêtre ouverte et simuler un échec de déploiement depuis une deuxième session sans déplacer les liens de profil. Le gestionnaire relit le dernier résultat et bloque l’installation tant que le déploiement reste incertain. Il vérifie encore l’âge du résultat et sa référence Nix après la saisie du mot de passe. |
| Haute | `operations.py:155,186–201` | Changer le profil pendant la confirmation ou l’authentification. Un retour arrière exige maintenant que le système actif et la sélection correspondent toujours aux cibles examinées. |
| Haute | `modules/maintenance.nix:13–32`, `candidate.py:77–85` | Après un commit local propre, un script modifié pouvait accompagner une mise à jour de Nixpkgs. Le manifeste couvre aussi les fichiers natifs, scripts de migration, palettes et ressources du bureau. Le message indique le premier fichier différent. Le lien du matériel vers `/etc/nixos` reste pris en charge. |
| Moyenne | `gtk_tasks.py:56`, `gtk_projects.py:35,342`, `local.py:21–35` | Dans un dossier d’état jetable, tronquer les deux fichiers ou y écrire `{"pins":null}` et `{"roots":5}`. Les épingles par défaut et la recherche d’applications restent accessibles. Chaque fichier invalide est protégé contre l’écriture jusqu’à réparation. Voir [Accès de secours](desktop.md#accès-de-secours). |
| Moyenne | `project_actions.py:19–90` | Choisir un éditeur permanent, puis annuler l’ouverture quand direnv refuse le projet. Un choix annulé ou une écriture en conflit ne fuit plus dans la prochaine sauvegarde. |
| Moyenne | `desktop.py:61–73`, `gtk_projects.py:292–302` | Livrer une demande entre l’enregistrement D-Bus et la construction du bureau. La dernière demande utile est retenue. La sélection du lanceur utilise le défilement natif de GTK, y compris pour les boutons imbriqués. Le test Sway attend l’abonnement effectif avant la première demande. |
| Moyenne | `modules/settings.nix:82–89` | Retarder de 38 s la réponse du service. Après expiration du client GLib, le lanceur Python répétait la commande en attente. Un clic pouvait donc ouvrir puis fermer le menu. `framework-window` vérifie désormais la présence du service avant de choisir entre le client GLib et le démarrage Python. Un dépassement de délai est signalé sans deuxième envoi. |
| Moyenne | `dialogs.py:405–414` | Faire disparaître le chemin du journal entre deux lectures. Le panneau Textual garde le même descripteur pour calculer la taille et lire les derniers 4 Kio. Une rotation ne ferme plus le suivi. |
| Basse | `modules/settings.nix:143–168` | Une retouche GTK invalidait le rendu des modèles, le wrapper Neovim et le thème GRUB. Deux ensembles de sources limités aux générateurs et un contrôle GTK dans `system.checks` isolent les dépendances. |

## Mesures reproductibles

- Dans une copie avec matériel de test, modifier `config/bash/interactive.bash`, `config/waybar/tasks.c`, `migrations/rename-links.bash` et `settings/palettes/interface.json`. Comparer les empreintes générées pour `/etc/framework/update-inputs.json`. Sur les quatre changements, aucun n’était détecté avant la correction, tous le sont après. L’inventaire passe de 100 à 191 fichiers sur cette copie. Un fichier témoin de `settings/local` reste exclu.
- Ajouter un commentaire dans `gtk_projects.py` et réévaluer les chemins Nix du programme graphique, du rendu, de Neovim et du thème. Les quatre changeaient auparavant. Seul le programme graphique change désormais parmi ces quatre résultats. Le contrôle GTK continue de tourner. Cette mesure porte sur les entrées de construction, sans extrapolation au temps de démarrage réel.
- Les huit cas de démarrage, suivi du journal, retour arrière et mise à jour ont été rejoués avec les sources Python du commit initial et les nouveaux tests. Les huit échouent sur ces sources et réussissent avec les corrections.

## Vérification

Les commandes suivantes utilisent le Nixpkgs épinglé. `tests/fresh-install.sh` se lance sur un résultat de construction, sans activation.

```bash
bash tests/quality.sh
bash tests/settings.sh
bash tests/settings-generated.sh
bash tests/fresh-install.sh ./result
```

Pour le bureau, utiliser une session Sway de test isolée avec un dossier personnel temporaire. Lancer les [tests GTK](verification.md) avec affichage, puis `tests/desktop-panels.py` avec PyGObject, le service Framework déjà démarré et ses panneaux fermés. Ne pas injecter de fichiers endommagés dans le profil habituel.

Pour simuler un bureau lent, mettre le `framework-window` construit dans le `PATH` et lancer `dbus-run-session -- python3 tests/desktop-panels.py --delayed` avec PyGObject. Le processus de test joue le rôle du bureau sur son bus privé. Il laisse volontairement expirer l’attente du client avant de compter les demandes reçues. Le code de sortie non nul du client est attendu dans ce seul scénario.

## Résultats sur NixOS 26.11.2320.ff8c1669a92f

| Contrôle | Constat |
|---|---|
| Qualité | `tests/quality.sh --inside` réussi avec les outils temporaires du Nixpkgs épinglé. Statix, deadnix, nixfmt, ShellCheck, shfmt, Luacheck, StyLua, Ruff, basedpyright et `git diff --check`. |
| Réglages sans affichage | `tests/settings.sh --inside` a validé 243 tests. Quatre tests graphiques sont ignorés dans ce mode. |
| GTK sous Sway | Les quatre tests séparés ont réussi dans une VM QEMU sans réseau. Ils couvrent l’annulation des réglages audio, la recherche avec historique illisible, la sélection après analyse des projets et les dialogues de mise à jour. Les 17 avertissements de la dernière exécution viennent de `gi/events.py` dans PyGObject, qui utilise encore les politiques de boucle asyncio dépréciées. L’avertissement lié à `get_allocation()` dans le lanceur a disparu. |
| Construction | Simulation réussie avec les préférences versionnées et un fichier matériel de test. Construction réelle dans une copie sans les cinq IDE JetBrains ni le manuel HTML de NixOS, faute d’espace pour la totalité. Les préférences versionnées restent inchangées. |
| Sorties Nix | Les 77 fichiers générés et les deux fichiers du thème GRUB minimal sont identiques octet par octet à ceux du profil de référence. Fermeture NAR du profil réduit de 14 048 402 128 à 14 048 415 888 octets, soit 13 760 octets supplémentaires. La correction de largeur du lanceur a réutilisé le rendu, Neovim et le thème. |
| Modèles | `tests/settings-generated.sh` a construit les modèles, revérifié GTK après une retouche de l’interface et réutilisé le rendu. Le contrôle rejette toujours un raccourci en conflit, la désactivation du verrouillage et une préférence redirigée par lien symbolique. |
| Profil neuf | `tests/fresh-install.sh` a réussi sur le résultat final avec un dossier personnel vide. Il couvre les liens de connexion, les réglages de verrouillage et des touches média, Neovim, les projets C, C++, Rust, Python, Go et Solid, les renommages multi-fichiers des quatre premiers et le débogage Python avec et sans environnement virtuel. Le premier adaptateur Python a signalé un démarrage lent avant de valider le point d’arrêt, la valeur surveillée et la reprise. |
| Lancement de Neovim | Huit lancements natifs par version, en alternant l’ordre, chaque fois dans un nouveau dossier personnel. La sonde du gestionnaire vérifie le chargement de `framework` et de `:Shortcuts`. Médiane initiale de 354 ms (223–1 081 ms), finale de 404 ms (116–1 007 ms). La dispersion sous charge ne permet pas de conclure à une différence de vitesse. |
| Gestionnaire | Les 191 empreintes du profil construit correspondent aux 190 sources du dépôt et au matériel temporaire. Avec le manifeste réel dans une copie Git, chacun des quatre changements a été commité séparément. Le contrôle a refusé les quatre états propres et accepté chaque restauration. |
| Validation du candidat | L’essai hors NixOS a buté sur l’absence de configuration D-Bus. Dans une VM hors ligne neuve, `candidate.check` a réussi à froid sur le profil construit. Sway a pris 21,6 s, Zellij 12,4 s et Neovim 44,6 s. Dans une autre VM après chargement préalable des binaires, les durées étaient de 12,6 s, 6,5 s et 13,8 s. Le délai par étape reste de 60 s. Une exécution isolée de Neovim sous forte charge a pris 65,8 s, donc une expiration reste possible sous émulation. |
| Démarrage avec état illisible | Dans Sway en 1 024 × 768, la première demande envoyée dès l’enregistrement D-Bus a ouvert une seule fenêtre du même processus avec cinq applications par défaut. Les deux fichiers endommagés sont restés intacts. Le retour à la ligne du diagnostic ramène le menu de 878 × 632 à 680 × 632. Le remplacement de panneau, les vingt demandes successives et le masquage final ont réussi. |
| Livraison des demandes | Un essai sous forte charge n’a montré aucun menu malgré un code de sortie nul. Sur un bus privé avec réception retardée, le lanceur précédent a émis deux demandes pour une seule commande. Avec le paquet corrigé, `tests/desktop-panels.py --delayed` a confirmé une seule réception. Un essai indépendant sans retard a également reçu une commande unique, avec succès du client. L’absence de service a été testée avec des commandes simulées. |
| Paquet final sous Sway | Dossier personnel vierge et surveillance D-Bus dès le début. Une seule activation `show` a ouvert une seule fenêtre de 680 × 632 dans le processus du bureau. `tests/desktop-panels.py` a validé le remplacement de Settings, vingt demandes et la fermeture finale. Un message de déconnexion IPC est apparu à l’arrêt du compositeur de test après les assertions. |

## Limites

Les mesures du candidat et du menu avec fichiers illisibles précèdent la dernière correction du double envoi dans `framework-window`. La construction suivante a réutilisé les mêmes générateurs, programmes Python, Neovim et thème. Le lanceur modifié a ses propres essais sur D-Bus et dans Sway.

Le banc utilise des profils jetables. Les confirmations, les changements de profil et les opérations privilégiées sont simulés. Aucun essai d’activation, de modification de l’ESP, de suppression de génération ou de redémarrage du poste. Un outil administrateur extérieur à Framework peut encore modifier les générations entre deux contrôles. Les latences du processeur émulé et du magasin Nix partagé en 9p ne représentent ni VirtualBox ni le Framework physique.
