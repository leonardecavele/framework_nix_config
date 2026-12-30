# Stabilisation et cohérence des interfaces

30 décembre 2026 · Seconde passe sur [`bbf30d2`](https://github.com/leonardecavele/framework_nix_config/tree/bbf30d25d03a69d91518433f4a1f3ffacf827b65) · NixOS `26.11.2320.ff8c1669a92f`

## Décision pour le poste quotidien

**Bilan de la livraison** — 3 constats de priorité haute, 5 de priorité moyenne et 1 de priorité basse. Les 268 tests sans affichage et les 5 essais GTK ont réussi. L’évaluation complète à blanc et la construction du profil allégé ont abouti. Le démarrage physique, les cinq IDE JetBrains et le manuel HTML ne sont pas validés par cette construction.

[Défauts et corrections](#défauts-vérifiés-et-corrections) · [Contraste](#lisibilité-des-palettes) · [Bureau et terminal](#audit-graphique-et-ergonomie) · [Mesures](#construction-empreinte-et-performances) · [Tests](#vérification-et-prévention-des-régressions) · [Limites](#limites-et-prochaine-vérification-utile)

Conserver le bureau, ses logiciels et les conventions de navigation. Le risque le plus important venait de la différence entre ce que l’interface montrait et ce que le système pouvait réellement faire. Deux cas méritaient une correction avant tout déploiement sur le portable. Une partition de démarrage pouvait disparaître pendant l’authentification. Un écran désactivé pouvait ensuite empêcher la réouverture des réglages d’affichage.

Cette passe complète la [première stabilisation](stability.md). Les mesures ci-dessous portent sur les parcours rejoués, avec des profils et des données jetables. La [procédure quotidienne](settings.md#framework-update) reste courte.

- Pour vérifier où en est une mise à jour, ouvrir **Updates**. `F5` relit le résultat local.
- Pour demander une préparation, choisir **Check & prepare**. Relire le rapport avant **Review update**. On peut annuler la revue et conserver la génération préparée.
- Si l’action manque, suivre l’indication sur la page. Pour le diagnostic, ouvrir **Update report** puis **Previous operations** si nécessaire. Pour un choix de configuration en attente, revenir à **Overview**.
- Si une sortie vidéo change pendant l’aperçu, laisser le retour automatique s’effectuer avant de refaire la disposition.

Aucune modification de la configuration active, du menu de démarrage, des générations, du calendrier de maintenance ou des identifiants privés de la machine. Les essais sur NixOS ont eu lieu dans des environnements séparés. Le dépôt garde son canal épinglé et sa configuration sans flakes.

## Défauts vérifiés et corrections

Les chemins Python ci-dessous partent de [framework_settings](../tools/framework-settings/framework_settings). Les numéros désignent les points d’entrée de la version corrigée. Les scénarios qui impliquent un profil, une authentification ou une panne de montage utilisent des doubles de test. Ne pas les reproduire en démontant la partition EFI du poste.

| Priorité | Localisation | Reproduction et cause | Comportement obtenu |
|---|---|---|---|
| Haute | [generations.py](../tools/framework-settings/framework_settings/generations.py) L140, [candidate.py](../tools/framework-settings/framework_settings/candidate.py) L27, [operations.py](../tools/framework-settings/framework_settings/operations.py) L190, 198, 227 et 264 | Simuler une ESP absente avant la revue ou retirée pendant la demande de mot de passe. La rétention contrôlait les montages, les autres opérations avaient des contrôles différents. Avec `/boot/efi` monté et `/boot` séparé absent, la préparation pouvait continuer. | Contrôle partagé de l’ESP et du montage séparé déclaré. Nouvelle vérification avant l’écriture privilégiée, y compris au retour arrière. Une construction seule reste possible. |
| Haute | [displays.py](../tools/framework-settings/framework_settings/displays.py) L32–42, 87 et 148 | Sous Sway 1.12, choisir **Only** avec deux sorties puis relire la disposition. Une sortie désactivée n’avait plus de champ `scale`. La lecture levait `KeyError`. Modifier ensuite l’échelle de la sortie active pendant l’aperçu. Seuls les noms des connecteurs étaient comparés. | Une sortie éteinte peut être relue. **Keep** compare les noms, l’état, le mode, la position et l’échelle des sorties actives. Une prévisualisation expirée ou modifiée est refusée. Des données de secours invalides déclenchent la tentative de réactivation de toutes les sorties. |
| Haute | [updates.py](../tools/framework-settings/framework_settings/updates.py) L92–143 et 159 | Préparer A puis sélectionner B indépendamment. L’ancien reçu pouvait transporter vers B le détail des tests de A. Démarrer une génération de secours sans changer le profil pouvait aussi laisser une version active obsolète. | La page réidentifie le système en cours. Un profil étranger n’hérite ni du résultat de construction ni du détail des tests. La comparaison précédente est retirée si la version active a changé. Une demande fondée sur des cibles obsolètes est refusée. |
| Moyenne | [gtk_config.py](../tools/framework-settings/framework_settings/gtk_config.py) L154–181, [ui.py](../tools/framework-settings/framework_settings/ui.py) L505, [deployment.py](../tools/framework-settings/framework_settings/deployment.py) L82 | Ouvrir Updates, appuyer sur `F2` puis `F8`. Les contrôles masqués restaient accessibles par les touches. Dans Textual, deux appels ont été observés avec un substitut à `operation`. Une confirmation restait nécessaire dans le vrai parcours. | Aucun appel direct depuis Updates. Les raccourcis des préférences fonctionnent à nouveau en quittant la page. Le menu explicite `F3` reste disponible. Les deux vues retirent le changement immédiat et le retour arrière en mode intégré. |
| Moyenne | [update_view.py](../tools/framework-settings/framework_settings/update_view.py) L20–59, [gtk_updates.py](../tools/framework-settings/framework_settings/gtk_updates.py) L16 et 67, [updates_ui.py](../tools/framework-settings/framework_settings/updates_ui.py) L50–117 | Enregistrer un réglage sans l’appliquer, ouvrir la page avec une session inconnue, un brouillon ou une application non vérifiée. Le moteur pouvait refuser tardivement une action présentée comme disponible. Les mots de recherche différaient. | Une règle commune fournit les motifs de blocage. Les recherches `nixpkgs` et `upgrade` retrouvent la page dans Config graphique et terminal. Les contrôles indépendants du moteur restent en place. Le rapport utilise **Next boot** quand le statut est en attente. |
| Moyenne | [gtk_desktop.py](../tools/framework-settings/framework_settings/gtk_desktop.py) L206 et 279, [gtk_config.py](../tools/framework-settings/framework_settings/gtk_config.py) L93, [cli.py](../tools/framework-settings/framework_settings/cli.py) L14 | Masquer Config, enregistrer depuis un second processus, revenir. La fenêtre gardait l’ancien instantané malgré la lecture d’une nouvelle session. Un résultat de recherche **Overview** pouvait reprendre **Appearance**. | Réouverture sur l’état récent si la fenêtre était propre. Le brouillon local est conservé en cas de concurrence et la sauvegarde en conflit reste refusée. L’ouverture générique et une destination explicite sont distinctes. |
| Moyenne | [palette.py](../tools/framework-settings/framework_settings/palette.py) L56–119, [settings.tcss](../tools/framework-settings/framework_settings/settings.tcss) L14–48, [Waybar](../config/waybar/style.css), [Neovim](../config/nvim/lua/framework/init.lua) L21–56 | Choisir un accent jaune clair sur fond clair. Le rôle d’aplat servait aussi pour du texte. Le texte du compteur rouge dépendait de la couleur du bouton principal. | Une variante lisible est calculée pour les textes. Les fonds conservent leur accent. La couleur sur le compteur rouge et sur l’alerte Sway est indépendante de l’accent. Les modèles des outils du terminal suivent ces rôles. |
| Moyenne | [gtk_window.py](../tools/framework-settings/framework_settings/gtk_window.py) L61 et 504, [gtk_config.py](../tools/framework-settings/framework_settings/gtk_config.py) L58–91 et 263 | À 710 × 520 avec Inter 20 pt, le pied de fenêtre ne réservait que 66 px à l’état. Le titre des mises à jour était coupé. À 13 pt, le rapport était sous le bord du panneau après un échec. | Le titre et la navigation peuvent revenir à la ligne. Les boutons sont regroupés et le statut prend sa propre ligne si nécessaire. Le rapport dispose d’un bouton fixe, indépendant du défilement. |
| Basse | [register.py](../tools/framework-settings/framework_settings/register.py) L116, [gtk_config.py](../tools/framework-settings/framework_settings/gtk_config.py) L390, 437 et 485, [ui.py](../tools/framework-settings/framework_settings/ui.py) L169 | Comparer une opacité active, enregistrée et modifiée. La même valeur pouvait apparaître sous la forme `0.78` ou `78%`. En réduisant le terminal, la fin de l’aide clavier disparaissait. | Pourcentages et points cohérents dans les comparaisons, y compris les valeurs par défaut. La saisie garde le format du schéma. Les indications courtes suivent le redimensionnement et ne remplacent pas un message d’opération. |

Aucun défaut critique démontré dans ce périmètre. « Haute » désigne un risque de déploiement incorrect, de mauvais diagnostic avant un démarrage ou de perte d’accès à la configuration d’écran. Les problèmes qui compliquent la lecture ou la décision sans écriture silencieuse sont classés en priorité moyenne ou basse.

## Lisibilité des palettes

La mesure utilise `palette.contrast` sur des couleurs sRGB. Pour chaque canal de l’accent, les six valeurs testées sont 0, 51, 102, 153, 204 et 255. Les 216 combinaisons utilisent `#F5F5F5` et `#212121` pour la surface et le texte. Un cas est compté une seule fois si l’un des fonds `surface`, `selection`, `surfaceAlt` ou `field` est insuffisant. Les seuils de cette vérification sont 4,5 pour un texte et 3 pour un contour.

| Paires mesurées | Avant | Après |
|---|---:|---:|
| Accents sous le seuil pour un texte sur fond clair | 162 / 216 | 0 / 216 |
| Accents entraînant un texte secondaire sous le seuil | 44 / 216 | 0 / 216 |
| Accents avec contour de focus sous le seuil | 78 / 216 | 0 / 216 |
| `#FFDD00`, texte sur sélection | 1,19 | 6,22 |
| `#FFDD00`, texte sur la surface principale | 1,24 | 6,46 |
| `#FFDD00`, chiffre du compteur sur rouge | 2,87 | 7,32 |
| `#87D7FF`, texte sur sélection | 1,39 | 6,53 |
| Monochrome, texte accentué sur sélection | 10,21 | 10,21 |

Les tests couvrent aussi un panneau à 92 % d’opacité sur fond noir. Pour Moss et Plum, les contrastes secondaires simulés passent respectivement de 4,32 à 5,95 et de 4,34 à 5,97. La couleur du texte est choisie en fonction de son fond. La préférence personnelle reste intacte.

Le rendu a été exercé pour Monochrome, Moss, Plum, White, Latte, Mars Express et quatre accents personnalisés. À chaque passage, génération des 16 modèles natifs, des icônes et du style GTK, recherche de marqueurs de couleur non résolus, vérification de la couleur du curseur et du compteur, `bash -n` et `zellij --config … setup --check`. Les dix passages ont abouti. Le contrôle porte sur les paires et configurations indiquées. La transparence libre de Kitty au-dessus d’une image quelconque, l’anticrénelage, le daltonisme et les couleurs imposées par des applications tierces demandent une vérification visuelle distincte.

## Rejouer les mesures de contraste

Lancer depuis la racine du dépôt. Le script ne lit que les modules Python et les palettes. Rejouer sur l’ancien commit dans une copie séparée pour retrouver la colonne de départ.

```bash
PYTHONPATH=tools/framework-settings python3 -B - <<'PY'
from itertools import product
from pathlib import Path
from framework_settings import palette

bad = dict.fromkeys(("accentText", "textMuted", "focus"), 0)
for rgb in product(range(0, 256, 51), repeat=3):
    colors = palette.colors(Path("settings"), "custom", {
        "appearance.accent": "#%02x%02x%02x" % rgb,
        "appearance.surface": "#F5F5F5",
        "appearance.text": "#212121",
    })
    for role in bad:
        fg = colors.get(role, colors["accent"])
        ratio = min(palette.contrast(fg, colors[k])
                    for k in ("surface", "selection", "surfaceAlt", "field"))
        bad[role] += ratio < (3 if role == "focus" else 4.5)
print(bad)
PY
```

## Audit graphique et ergonomie

### Protocole d’affichage

L’application GTK 4 a été lancée dans QEMU avec le noyau Linux 6.18.66, D-Bus, un Sway sans écran physique, le moteur Pixman et le rendu GTK Cairo. L’écran virtuel mesure 1 024 × 768. La fenêtre normale mesure 992 × 738, la fenêtre étroite 710 × 520. Les deux tailles de police testées sont Inter 13 et 20 pt. Les captures utilisent Grim. Les reçus d’actualisation ont été simulés pour parcourir les états sans solliciter un serveur de mise à jour.

Les mesures s’appuient sur les dimensions et minima remontés par GTK, la zone de défilement et l’état d’ellipse de Pango. Elles distinguent un texte coupé horizontalement d’une section consultable en faisant défiler la page. Pour les deux captures d’apparence initiales, le premier environnement de test oubliait le lien `/etc/wallpapers`. Après correction de l’environnement, l’aperçu Mars Express fonctionnait déjà. Aucune modification du fond ni de son chemin n’a été nécessaire.

| Situation | Constat de départ | Contrôle final |
|---|---|---|
| Overview, 710 × 520, 20 pt | L’état n’avait que 66 px. On lisait « All … ». | Le statut dispose de 652 px et reste lisible sur sa propre ligne. |
| Échec, 710 × 520, 20 pt | Le titre affichait « Framework Up… ». | Le titre revient à la ligne. Le message en bas dispose de 652 px. |
| Maintenance, 992 × 738, 13 pt | « Clipboard & capture » coupé dans un libellé de 158 px. | Intitulé lisible sur deux lignes. La barre latérale conserve sa largeur. |
| Échec, 710 × 520, 13 pt | L’accès au rapport était sous la limite du premier écran. | Le bouton de 140 px est immédiatement accessible. Le texte de statut garde 370 px. |
| Apparence, 992 × 738 | Le bouton de couleur s’étirait à la hauteur de la vignette. Les tailles n’utilisaient pas les mêmes unités. | Le bouton est centré verticalement. Les deux tailles indiquent les points. |

Trois libellés tronqués détectés dans les 14 vues initiales, aucun dans les 14 mêmes vues finales. Les quatre vues supplémentaires couvrent une session inconnue, un blocage de mise à jour et deux variantes de navigation. Le contrôle final porte sur le même code Python que le paquet livré, avec les mêmes feuilles de style et la même palette. Les deux répertoires de sources ont été comparés octet par octet.

La première tentative de correction calculait la disposition à partir de la taille des boutons avant le traitement de la nouvelle feuille de style. Le changement de police durant une même boucle GTK conservait parfois les anciennes mesures. Le test a reproduit la troncature. La version finale réserve une seconde ligne quand la largeur disponible tombe sous 33 fois la taille de police logique. Ce seuil est local à Config. Le compromis est une ligne de moins pour le contenu défilant à grande taille.

### Terminal et navigation au clavier

Un pilote Textual a ouvert **Updates**, **General** et **Overview** et redimensionné chaque vue sur 14 formats, de 48 × 14 à 180 × 42. Sur les 42 combinaisons, aucune commande visible des deux barres n’a dépassé la limite droite de son conteneur. À 48 colonnes, l’ancienne aide pouvait finir au milieu d’une touche. Elle tient maintenant sur une ligne avec `Enter Open   F5 Refresh   Esc Back`. Le détail reste défilable. Le test a également vérifié que la mise à jour du résultat en arrière-plan ne déplace pas la sélection vers l’installation.

| Intention | Config graphique | Terminal |
|---|---|---|
| Voir les mises à jour | Navigation **Updates** ou recherche | Onglet **Updates**, recherche ou `F3` |
| Relire le statut | **Refresh F5** | `F5` |
| Préparer | **Check & prepare** | Même libellé |
| Décider | **Review update**, annulation par défaut | Même libellé et même annulation |
| Lire ou exporter | **Update report**, barre fixe | **View or export report…**. En lecture seule, consultation uniquement |
| Comprendre un échec | **Previous operations** sur la page ou par `F3` | **Previous operations** dans la liste ou par `F3` |
| Revenir aux préférences | Choisir une rubrique dans la navigation | Quitter la recherche, puis `Échap` pour revenir à **Overview** |

Les vues gardent des contrôles adaptés au clavier ou à la souris. L’activation des opérations relève de [deployment.py](../tools/framework-settings/framework_settings/deployment.py) et du moteur de déploiement. La saisie des touches dans Kitty et Zellij sur le portable n’a pas été mesurée par le pilote Textual. Aucun changement de raccourci Sway, Kitty, Zellij ou Neovim dans cette passe.

### Écrans multiples

Un second essai utilise deux sorties Sway virtuelles de 1 280 × 720 et 1 024 × 768. Le test désactive la seconde et règle la première à 1,5. La réponse IPC de la sortie éteinte omet `scale`. La première exécution a reproduit l’exception de lecture. Après correction, la relecture a réussi.

Un autre client a ensuite modifié l’échelle active à 1,0. **Keep** a refusé la confirmation. Le test a rétabli 1,5, confirmé la disposition attendue, puis vérifié le retour aux deux sorties initiales. L’IPC et les changements Sway sont réels. Le minuteur systemd et le redémarrage de Kanshi sont simulés. L’essai ne démontre ni l’expiration effective du minuteur après 25 secondes ni la détection d’un écran physique débranché.

## Construction, empreinte et performances

Les contrôles ont utilisé un magasin Nix de laboratoire et le jeu de paquets épinglé par [nixpkgs-channel](../nixpkgs-channel). Les outils de revue sont temporaires. Pas de nouvelle entrée dans les paquets du poste ni de nouveau service. Le matériel du laboratoire est synthétique. Le profil de référence conserve les choix par défaut pendant l’évaluation à blanc. Pour construire réellement dans le volume disponible, le laboratoire retire uniquement CLion, GoLand, PyCharm, RustRover, WebStorm et le manuel HTML. Les préférences du dépôt ne changent pas.

| Indicateur | Départ | Livraison |
|---|---:|---:|
| Évaluation à blanc du profil par défaut | 24 s | 36 s |
| Construction réelle du profil allégé | 283 s | 90 s |
| Chemins dans la fermeture de dépendances | 1 533 | 1 533 |
| Taille NAR cumulée, en octets | 14 048 415 896 | 14 048 421 160 |
| Entrées du manifeste contrôlées | 191 / 191 | 191 / 191 |
| Vérification d’installation neuve, profil allégé | 176 s | 184 s |

La variation est de 5 264 octets. Les noms et versions des dépendances restent identiques. Huit des 77 fichiers générés changent avec les préférences du laboratoire. Le résultat GRUB garde son chemin dans le magasin. Les temps de construction ne mesurent pas une accélération du système. La première construction a dû remplir le cache. Les suivantes ont réutilisé des dérivations et partagé le processeur avec des invités QEMU. La taille NAR est une mesure de sérialisation des chemins, pas l’occupation physique du SSD.

### Neovim

Pour mesurer le démarrage, 20 lancements par version après deux essais de chauffe ont alterné l’ordre initial et final par paire. Chaque appel à `nvim --headless -i NONE` vérifie le chargement de Catppuccin Latte et quitte avec `+qa`. Le dossier personnel est neuf à chaque fois. Les colonnes de temps mesurent la durée écoulée et le temps processeur du processus. La mémoire est le maximum résident mesuré par `wait4` pour chaque lancement, puis résumé par la médiane.

| Profil | Durée médiane | CPU médian | Pic RSS médian | Plage des durées |
|---|---:|---:|---:|---:|
| Initial | 409,9 ms | 402,3 ms | 16 660 Kio | 176,6–1261,3 ms |
| Final | 432,6 ms | 413,0 ms | 16 660 Kio | 106,5–920,2 ms |

Ces mesures ont eu lieu sur l’hôte du laboratoire, avec des constructions et machines virtuelles en parallèle. La dispersion empêche de conclure à un gain ou à une dégradation perceptible. Ce scénario ne mesure ni le démarrage de Sway dans VirtualBox, ni l’ouverture d’un gros projet, ni la latence des serveurs de langage.

Une vérification complémentaire de Neovim avec un accent blanc, injecté au démarrage depuis des palettes produites par Nix, donne `CursorLineNr` blanc puis `#646464`, et `FloatBorder` blanc puis `#7A7A7A`. Le menu sélectionné reste noir sur blanc. Le contraste de la ligne active contre la surface déclarée passe de 1,09 à 5,43. Les essais ont utilisé le mode sans interface graphique.

## Vérification et prévention des régressions

Les résultats des suites ciblées sont inclus dans la suite générale. Ils ne s’additionnent pas au total. Les contrôles se lancent depuis un clone de confiance dans un environnement Nix ayant le canal attendu.

```bash
bash tests/quality.sh
bash tests/settings.sh
bash tests/settings-generated.sh
bash tests/fresh-install.sh /chemin/vers/le/resultat
```

Le dernier argument doit désigner le système construit. La commande de test ne l’active pas. Dans le laboratoire, les deux premiers scripts ont été lancés avec `--inside` dans un environnement équivalent préparé au préalable. Pour les scénarios graphiques, les tests ont également reçu PyGObject, les dépendances de l’application et un affichage Wayland isolé.

| Contrôle | Résultat et portée |
|---|---|
| Qualité | `statix`, `deadnix`, `nixfmt`, ShellCheck, shfmt, Luacheck, StyLua, Ruff, basedpyright et `git diff --check` terminés sans erreur. Luacheck a contrôlé 29 fichiers. |
| Régressions du système | Sur la base, 10 échecs ciblés sur les montages et profils, 6 sur l’affichage et 1 sur la génération démarrée. Après correction, les 122 tests des six suites ciblées sont passés. |
| Préférences et interfaces | 268 tests réussis sans affichage. Les 5 tests graphiques ignorés dans cette exécution ont ensuite réussi sous Sway dans un invité QEMU. Le test du pied de fenêtre couvre le passage de 13 à 20 pt puis le retour à 13 pt. |
| Génération des modèles | `tests/settings-generated.sh` a réussi. Le changement GTK seul a réutilisé les modèles. Le verrouillage désactivé, le conflit de touches et le lien symbolique interdit restent rejetés. |
| Installation avec dossier personnel vide | `tests/fresh-install.sh` a réussi sur les deux profils allégés. Contrôles de liens, Bash, fond et verrouillage configurés, raccourcis Feishin, éditeur sans cache, Git, renommages sur plusieurs fichiers en C, C++, Rust et Python, projets Go et Solid, débogage Python avec et sans environnement virtuel. |
| Modes de secours | Deux sessions sur le même clone ont exercé la relecture d’une modification externe puis le refus d’écraser une modification concurrente avec un brouillon privé. L’annulation d’une revue conserve le résultat et n’appelle pas l’installation. |

Le premier passage GTK a révélé une erreur dans la préparation du test. Le jeu de données indiquait un système actif fictif mais gardait le profil réel de l’invité. Quatre essais ont réussi, le cinquième a attendu une action justement bloquée par la différence de profils. [conftest.py](../tests/settings/conftest.py) isole désormais les deux chemins. Les essais avec un système installé déclarent explicitement l’état attendu. La condition de sécurité de l’application a été conservée.

Les tests les plus utiles à relancer après modification se trouvent dans [test_operations.py](../tests/settings/test_operations.py), [test_updates.py](../tests/settings/test_updates.py), [test_hardware.py](../tests/settings/test_hardware.py), [test_updates_ui.py](../tests/settings/test_updates_ui.py), [test_gtk_updates.py](../tests/settings/test_gtk_updates.py), [test_tasks.py](../tests/settings/test_tasks.py) et [editor.lua](../tests/editor.lua).

Les 18 vues finales ne présentent aucun débordement horizontal ni superposition des commandes contrôlées. L’espace vertical disponible pour le contenu à 20 pt passe de 335 à 294 px sur Overview et de 335 à 247 px sur Updates après échec. La feuille d’apparence conserve son aperçu Mars Express. Les vérifications du mixeur s’arrêtent à l’attente du serveur PipeWire dans cet invité.

La suite GTK finale émet 17 avertissements de dépréciation dans PyGObject avec Python 3.14.10. La construction Nix signale aussi le même avertissement `install-info` pour `gawknotes.info` sur les deux profils. Les deux contrôles terminent avec un code nul.

## Limites et prochaine vérification utile

| Quand | Contrôle à effectuer | Point de vigilance |
|---|---|---|
| Première session réelle du Framework | Affichage interne, écran externe, station d’accueil, sortie de veille et retour d’affichage | Les écrans virtuels ne reproduisent pas les modes EDID, le branchement à chaud ou les arrondis propres au pilote. |
| Premier déploiement volontaire | Relire les deux montages, comparer le profil actif et celui du prochain démarrage, garder une génération de secours | Le garde-fou vérifie la présence des montages attendus. Il ne prouve ni l’identité du support ni le bon fonctionnement du firmware. Aucun essai d’écriture de l’ESP, de démarrage Windows ou de retour arrière réel. |
| Premier usage quotidien | Touches dans Kitty et Zellij, contraste sur le vrai fond, son et verrouillage avant suspension | Le poste de test ne fournit ni véritable périphérique audio ni session personnelle. Le contrôle de configuration du verrouillage ne valide pas une authentification PAM. |
| Mise à jour du canal | Rejouer les tests GTK et contrôler les avertissements de PyGObject sur les politiques de boucle asyncio | Les avertissements de dépréciation observés proviennent de `gi/events.py`. Aucun filtre de masquage ni contournement local ajouté. |
| Changement de police ou de thème | Vérifier les vues compactes et la sélection du terminal à la taille maximale | Le seuil de mise en page est calibré pour Inter. Les captures ne couvrent pas toutes les longueurs de noms, chemins ou messages d’erreur. |

Le prochain travail à forte valeur est une validation matérielle avec les vrais écrans et le profil complet. Le dépôt ne gagne ni service de surveillance supplémentaire ni infrastructure de test permanente pour remplacer cette étape.
