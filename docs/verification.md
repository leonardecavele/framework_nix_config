# Vérification et dépannage

Voir aussi les [tests du bureau Mars Express](desktop-verification.md), des lanceurs et des deux interfaces de réglages.

## Stabilisation du 30 décembre 2026

Le [rapport de stabilisation et de cohérence des interfaces](ux-stability.md) décrit les mesures, leurs limites et les contrôles reproductibles. Exécuter `bash tests/quality.sh` puis `bash tests/settings.sh`. Pour les tests GTK, utiliser une session graphique jetable avec les bibliothèques de l’application et PyGObject. Vérifier le nombre de tests ignorés sur chaque exécution.

Sur deux sorties virtuelles ou sur un banc de test, désactiver la seconde et rouvrir **Displays**. Pendant un nouvel aperçu, changer l’échelle depuis un autre client Sway et vérifier que **Keep** refuse la nouvelle disposition. Ne pas démonter de partition de démarrage pour reproduire les tests EFI. Les scénarios de perte du montage sont simulés dans `test_operations.py` et `test_updates.py`.

## Framework Update · 29 décembre 2026

Les vérifications portent sur un clone et des profils jetables. Le [parcours utilisateur](settings.md#framework-update) sépare consultation, préparation et installation.

| Essai exécuté | Résultat et périmètre |
|---|---|
| `tests/quality.sh --inside` et `tests/settings.sh --inside` dans des environnements temporaires du Nixpkgs épinglé | Qualité réussie. 184 tests réussis sans affichage. Le test GTK ignoré dans cette série a réussi séparément sous Sway dans QEMU. |
| `tests/settings/test_updates.py` | Dépôt Git et profils temporaires. Refus des redirections invalides, changements de série, régressions de version, espace insuffisant, EFI absent, préparation concurrente, reçu altéré et changements pendant l’authentification. Détection des succès partiels et publication du seul fichier de version vers un dépôt Git local. Téléchargement, construction et commandes privilégiées simulés dans cette suite. |
| Recherche et évaluation Nix réelles | Détection de `26.11.3810.c0e0185d28c3` depuis `26.11.2320.ff8c1669a92f`. Pour chacune, `nix-build --dry-run` sur le profil complet avec matériel factice donne la même dérivation que l’évaluation après modification du seul fichier de version dans une copie. |
| Construction réelle | Profil x86-64 à la version épinglée, racine temporaire, cinq IDE JetBrains désactivés pour la place disponible, manuel HTML désactivé à cause des restrictions de sockets du banc. Le chemin de sortie de `candidate.build` avec l’archive HTTPS est identique à la construction classique. Le profil complet et la publication suivante ont uniquement été évalués. |
| Unités et paramètres générés | `tests/settings-generated.sh` réussi. Vérification des exécutables du service, des empreintes et du calendrier. Sans `system.autoPrepare`, le service manuel reste disponible et les deux unités hebdomadaires disparaissent. L’épreuve de montage EFI a utilisé un montage privé. |
| Contrôles sur ce système construit, dans QEMU | Sway en validation, Zellij `setup --check` et chargement de la configuration Neovim réussis. Une erreur volontaire dans Sway, un KDL invalide et l’absence du module Neovim ont chacun arrêté la validation. `tests/settings/editor.lua` et `tests/desktop-panels.py` réussis. |
| Interfaces | Navigation Textual testée du petit terminal à la vue large. Dans la VM graphique à 800 × 600, recherche, annulation par défaut, lecture seule et conservation du brouillon ont été vérifiées avec des actions système simulées. À 20 pt, l’ouverture du volet dans une fenêtre de 710 × 520 portait sa largeur à 910 px. Elle reste désormais à 710 px. Certains libellés longs ont une infobulle. Avertissements de dépréciation de PyGObject et portails incomplets dans la VM. |

Pour reproduire, exécuter `bash tests/quality.sh`, `bash tests/settings.sh` puis `bash tests/settings-generated.sh`. Dans une session graphique jetable avec un affichage Wayland disponible, exécuter aussi le test GTK et vérifier qu’il a réellement été exécuté.

```bash
nix-shell -p gtk4 gobject-introspection \
  'python3.withPackages (ps: with ps; [ pygobject3 textual pillow secretstorage pytest ])' \
  --run 'PYTHONPATH=$PWD/tools/framework-settings python -m pytest -q -p no:cacheprovider tests/settings/test_gtk_updates.py'
```

Sur le poste déployé, vérifier le minuteur sur batterie puis sur secteur. Comparer `git status --short`, `readlink -f /run/current-system` et `readlink -f /nix/var/nix/profiles/system` avant et après **Check & prepare**. Fermer puis rouvrir le panneau pendant la construction. Annuler la revue doit conserver les mêmes cibles. Les essais ci-dessus n’ont ni authentifié une installation réelle ni modifié GRUB. L’installation, le démarrage physique, la reprise, le choix Windows et la restauration depuis GRUB restent à vérifier avec autorisation sur le poste.

## Relire le code

Depuis la racine du dépôt Git, lancer `bash tests/quality.sh`. Le script compare le Nixpkgs du shell à `nixpkgs-channel` puis utilise un `nix-shell --pure` temporaire. Pour tester une autre copie de la publication, passer `NIX_PATH=nixpkgs=/chemin/vers/nixpkgs` devant la commande. Le premier passage peut télécharger des outils. Le profil installé reste inchangé.

Les fichiers Nix suivis sont contrôlés par Statix, Deadnix et nixfmt. Ajouter les nouveaux fichiers à l’index pour les inclure. ShellCheck et shfmt couvrent les scripts Bash et POSIX, migration comprise. Luacheck et StyLua couvrent la configuration Neovim et ses tests. Ruff contrôle Python et son formatage dans `tools/` et `tests/settings/`. BasedPyright vérifie les erreurs de type de l’application avec l’interpréteur Textual, SecretStorage et Pillow du shell temporaire. Le contrôle refuse l’ancien nom dans les chemins et le contenu des modules, des configurations actives et des exemples. Les commandes et paramètres de formatage figurent dans [le script](../tests/quality.sh). Relire les corrections avant de les commiter séparément.

L’[audit de Framework Settings](framework-settings-audit.md) distingue les résultats actuels, essais en VM et contrôles sur matériel nécessaires. Le [rapport du 14 décembre](engineering-audit.md) précise les révisions et le matériel simulé. Les essais datés ci-dessous conservent leurs résultats historiques.

## Vérifier les deux interfaces

Le [bilan des évolutions du 15 décembre](daily-verification.md) distingue les essais effectués et la validation restante. Pour contrôler le routage, essayer `framework-settings`, `framework-settings --page quick --read-only`, `framework-config --read-only` et `framework-settings --section keybindings --app sway --read-only`. Les deux dernières commandes ouvrent la configuration. Avec un répertoire de dépôt introuvable, la première doit toujours ouvrir la session.

Sur le poste, comparer `git status --short` avant et après une consultation de l’audio et du réseau. Essayer `Super+p`, rechercher un projet Go, `F4`, `Échap` puis `Entrée`. Contrôler `:pwd`. Dans `Super+t`, relever `echo "$$"`, changer de répertoire, masquer et rappeler sur un autre bureau. Vérifier le même PID et le même chemin. Essayer `open "document de test.pdf"` avec un PDF connu. Tester une sélection dans chaque éditeur et Kitty, puis restaurer et supprimer cette entrée factice depuis le panneau. Le [guide quotidien](daily.md) indique les commandes de secours.

## Framework Settings

Exécuter depuis la racine du clone, avec le canal du dépôt et le compte ordinaire. Les deux premiers scripts ne requièrent pas de fichier matériel. Les commandes suivantes supposent le raccordement du clone à `/etc/nixos/configuration.nix`. Le test du profil complet attend les applications, touches et préférences par défaut. Pour tester une personnalisation, garder séparément une copie de référence avec les défauts.

```bash
bash tests/settings.sh
bash tests/settings-generated.sh
nix-build tests/grub-themes.nix --no-out-link
bash tests/quality.sh
nixos-rebuild build
bash tests/fresh-install.sh ./result
./result/sw/bin/framework-config --repo "$PWD" --read-only
```

`tests/settings.sh` utilise un shell temporaire avec pytest, pytest-asyncio, Textual, Pillow, SecretStorage et Git. `tests/settings-generated.sh` construit les modèles natifs sur une copie avec des valeurs différentes puis exige le refus d’un délai invalide, d’un raccourci ambigu et d’un lien à la place du fichier de préférences. Le test de profil ouvre les sections Neovim, masque un terminal modifiable puis recherche `rename` avec `:Settings! keybindings` dans un vrai pseudo-terminal avec un buffer modifié. Cette dernière étape exige un utilisateur non privilégié.

### Registre du 15 décembre 2026

Le point de départ `0e7b7c3` associait `F2` à la seule écriture du JSON. Au redémarrage, GRUB lisait encore la génération précédente. Dans le [nouveau parcours](settings.md#enregistrer-construire-et-publier), la décision se fonde sur les instantanés actif et prévu, y compris si le JSON est déjà enregistré.

| Contrôle | Résultat et limites |
|---|---|
| Tests Python | 73 réussites avec Textual, pytest et Pillow du canal. Tests sur copies temporaires, dont souris, navigation, recherche par auteur, conservation des alternatives, redimensionnement à 48×14, brouillon, enregistrement seul, application, échec et reprise. Appels privilégiés interceptés. Commit et envoi réels vers un dépôt Git local jetable. |
| Construction | Système x86-64 construit avec NixOS 26.11.2320.ff8c1669a92f et un fichier matériel de test. Rendu natif, contrôles négatifs et contrôle des ressources GRUB réussis. Les entrées étaient déjà disponibles dans le store. La disponibilité future des téléchargements reste à surveiller. |
| Qualité | `tests/quality.sh --inside` avec les outils temporaires du store, dont Statix, Deadnix, ShellCheck, Luacheck, nixfmt, shfmt, StyLua, Ruff et Basedpyright. L’amorçage du shell pur n’a pas été validé dans cet environnement. |
| Bureau | QEMU sans réseau, racine tmpfs, sortie virtuelle Sway 1260×800, Kitty et Zellij verrouillé. Clic Wayland sur **Boot menu**, flèches, `j`, `k`, `l`, `Échap`, sortie et navigation vérifiés. Les injections `wtype` par processus séparés ont perdu une touche. Même séquence observée correctement avec un seul clavier virtuel temporisé et via Zellij. |
| Rendu | Fond du terminal visible après suppression de la teinte de focus appliquée par Textual. Capture Minegrub transmise par le protocole Kitty via Zellij et repli par demi-blocs vérifiés visuellement. Les couleurs spécifiques aux contrôles restent opaques. Un environnement Kitty hérité d’une ancienne session peut nécessiter `i`. |
| Neovim | `tests/settings/editor.lua` réussi dans Neovim sans interface graphique sur la VM, avec le programme final et un vrai pseudo-terminal. Vérifie les deux sections, une recherche en lecture seule et la conservation d’un buffer modifié. |
| Déploiement | La VM de bureau démarre directement sur le noyau de test. Dans cette VM uniquement, le lien du profil initial pointe sur le système démarré. Aucune activation privilégiée depuis la nouvelle interface ni action **Restart now** réelle. Les tests simulent les changements de liens, les échecs tardifs et le changement de cible pendant l’authentification. |

#### Rendus GRUB

`nix-build tests/grub-themes.nix --no-out-link` contrôle vingt variantes des neuf thèmes graphiques. Il ouvre les images, lit les noms internes PF2, contrôle les références et les collisions de casse sur FAT. Le menu standard ne charge pas de thème. Ce test ne produit aucune preuve visuelle à lui seul.

Essai graphique séparé sous QEMU/OVMF, avec GRUB EFI, une ESP jetable et des entrées témoins. Le script de libellés de `modules/boot.nix` est appliqué deux fois au fichier de test et le résultat est contrôlé avec `grub-script-check`. Pour chaque mode, exposer la résolution dans l’EDID virtuel, vérifier `videoinfo`, puis capturer par QMP le menu, la ligne Windows, le sous-menu et la fin de liste après `End`.

Les onze présentations (dix choix dont les deux dispositions de Particle-circle) ont rendu quatre écrans distincts en 1024×768, 1280×720, 1920×1080, 2256×1504 et 2880×1920. Les 220 captures ont les dimensions attendues. Le délai a été allongé dans le banc de test pour permettre les captures. Les titres utilisent trente numéros de génération fictifs. Sans entrée Microsoft, le dernier numéro sélectionné sous Minegrub était bien `10408`. Sous Minimal, le chaînage a atteint un témoin EFI placé au chemin Microsoft. Aucun démarrage de Windows réel, aucun rollback du poste.

| Présentation | Constat et traitement |
|---|---|
| Minimal | Le rectangle dépassait la surface de 5 % sur deux axes et `custom` désignait le fichier au lieu du nom interne. Rectangle recentré sur les entrées, police `Hack Nerd Font Regular 35` déjà fournie. |
| Minegrub | Conservation des deux hauteurs de barre, du recadrage et du texte `I use NixOS btw!!`. Le faux compteur statique de paquets a laissé place à `NixOS`. |
| Standard, BGRT, Lain | Conservation du menu GNU sans image, du menu noir de BGRT sans logo ACPI spécifique et des ancrages relatifs de Lain. |
| Blue Screen of Life, CRT | Menu élargi en 1024×768 pour le premier. En 1280×720, petite police CRT et cadre large amont pour éviter de déformer le téléviseur. |
| Marathon | Icône centrale réduite et repositionnée à basse résolution. Numéro et mois-jour dans le volet étroit. Les identifiants de démarrage restent intacts. |
| Particle-circle | Superposition des instructions dimensionnée avec le fond. Référence à une boîte de terminal absente retirée. Fenêtre élargie en 1024×768. |
| OldBIOS | Références de police harmonisées avec `MBytePC230 Regular 16`. Comme Minimal, le thème ne dessine pas de compteur. Le délai GRUB reste actif. |

Les [sources et licences](settings.md#fonds-et-thèmes-grub) restent celles du catalogue. Les fichiers `previews/*.png` sont des captures réduites de ce banc à 1920×1080. `particle.png` représente la barre latérale et `window.png` la fenêtre. La présence d’une icône dépend du thème et de la classe GRUB. Aucun dessin de substitution n’a été ajouté.

Sur le Framework et dans VirtualBox, contrôler séparément les modes réels avec `videoinfo`, le facteur d’échelle, les deux ou trois entrées et le retour du sous-menu. Un repli du firmware peut afficher une variante préparée pour un autre rapport de forme. Le mode préféré reste 1920×1080. Les modes 3:2 proposés ne sont pas imposés.

### Résultats du 14 décembre 2026 (avant la refonte)

| Contrôle exécuté | Résultat et portée |
|---|---|
| Contrat, stockage et UI | 44 tests pytest réussis. Migrations, types, brouillons, modification externe, écriture interrompue, import/export, archives et liens dangereux, réinitialisation, conflits, filtres, entrées directes et navigation Textual sans affichage. |
| Git et erreurs | Commit ciblé sur un dépôt jetable avec un autre fichier déjà indexé, envoi vers un dépôt nu local, perte de connexion, reprise, divergence et historique. Échecs de construction, d’activation et de vérification simulés. |
| Génération et qualité | Tests de rendu réussis avec vérification KDL par Zellij. Statix, Deadnix, nixfmt, shfmt, ShellCheck, Luacheck, StyLua et Ruff réussis. Le contrôle existant de `:Shortcuts` a détecté le libellé perdu de `yy`. Les descriptions d’origine ont été restaurées avant la dernière exécution. |
| NixOS 26.11.2320.ff8c1669a92f | Matériel x86-64 de test, racine tmpfs. Dans QEMU hors ligne, deux réalisations de la dérivation standard ont donné `w4yqx0bsvirq74i60n12ddn90jjc5jn3-nixos-system-framework-26.11.2320.ff8c1669a92f`. Noyau, initrd, exécutable et données de la génération contrôlés. |
| Construction depuis l’outil | `Operations.run("build")` a réellement appelé `nixos-rebuild build` sans sudo. Sur le banc hôte, seul le générateur du manuel NixOS est sérialisé pour fonctionner sans sockets Unix. Comparaison des fichiers de session avec la dérivation standard. |
| Autre profil | Construction avec le nom `studio`, clavier français, verrou à douze minutes, thème et fond locaux, préférences éditeur et touches différentes, choix Windows et plusieurs outils retirés. Vérification du profil, de Zellij et de Neovim. |
| Régressions | Profil vierge sans privilèges réussi, avec exemples C, C++, Rust, Python, tests de liens, Bash, écran verrouillé vérifié par configuration, IDE et les deux terminaux `:Settings`. Deux tests pytest de l’exemple Python et arrêt réel du débogueur dans le shell de projet. |
| Sway, Kitty et Zellij | Session Wayland dans QEMU, sortie virtuelle, Kitty et Zellij réels. Sway a validé sa configuration. Lecture du panneau via Zellij et capture de la fenêtre. `j`, clic sur Bootloader, flèches et sortie par `q` vérifiés. Après le clic du pointeur virtuel, le test des flèches a nécessité de redonner le focus à la fenêtre Sway. |
| Opérations privilégiées | Dans QEMU, profil nommé sur tmpfs et scripts d’activation inertes. Les commandes réelles `nixos-rebuild boot --store-path`, `switch --store-path` et `switch --rollback` ont sélectionné A, B puis A. Aucune activation du poste, écriture EFI réelle, suppression de génération ou mise à jour du canal système. |

**Minimal GRUB Theme, choix par défaut.** Avant la correction de géométrie, les deux fichiers installés par Nix correspondaient octet par octet à ceux de l’archive 2353413. Le rendu du menu a été contrôlé sous QEMU/OVMF en 1920×1080 et 1024×768, ainsi que le défilement des générations en 1280×800. Le délai de cinq secondes sélectionne la génération courante. Les essais ont atteint les générations de test 41 et 35 et le chargeur EFI témoin pour Windows. Aucun démarrage de Windows réel.

Les dix archives des sept nouveaux thèmes ont été récupérées et vérifiées. Quinze rendus Nix ont été construits en incluant les variantes et Minegrub. Les huit thèmes graphiques ont été chargés dans GRUB sous QEMU/OVMF, avec une ESP jetable et des entrées de test. Contrôles à 1024×768, 1280×800 et 1920×1080. La demande 2880×1920 a basculé en 1280×800. Le test a notamment révélé une collision FAT dans Particle et un menu hors écran dans Lain. Les variantes corrigées ont été rejouées.

Six essais supplémentaires avec les options GRUB de la configuration finale ont abouti. Sous Minegrub, une entrée Windows de test a transmis le contrôle à un exécutable EFI témoin. Les sélections d’une génération précédente et de la plus ancienne ont donné les numéros attendus (41 et 35). Sous GRUB standard avec Windows préféré, le démarrage automatique a choisi le témoin lorsqu’il était présent, puis NixOS en son absence. Le rendu Marathon à 1920×1080 a montré les trois libellés courts en entier. Les menus d’essai utilisent des entrées factices et, pour les séquences interactives, un délai allongé. Ils n’ont démarré aucune installation Windows.

### Mesures et revue finale

Sur le banc x86-64, après arrêt des VM de test, lancement de la commande empaquetée en lecture seule sur `keybindings --app neovim` dans un pseudo-terminal de 112×32. Après une chauffe, médianes de neuf processus mesurées à l’apparition des identifiants de sélection dans le flux du terminal. Premier écran en 393 ms, passage de Project à GitPanel avec `j` en 31 ms, pic de mémoire résidente de 52 268 Kio. Avec la VM en activité, les mêmes médianes atteignaient 524 ms, 65 ms et 52 352 Kio. La mesure exclut le rendu physique de l’écran.

Pour `nvim --headless +qa!`, deux chauffes puis 21 exécutions par version dans un dépôt vide. Avant intégration, médiane de 49,20 ms et pic résident médian de 17 624 Kio. Après, 48,06 ms et 17 920 Kio. La variation de durée reste trop faible face au bruit observé pour conclure à un gain. L’éditeur lit les valeurs rendues. Python et Textual ne sont lancés qu’à la demande.

La relecture a porté sur les chemins de confiance, les permissions, les modes clavier, les paramètres conditionnels et la séparation entre rendu et interface. Les points à surveiller lors d’une mise à jour sont les titres produits par le générateur GRUB de NixOS, le format des archives amont, les règles communes aux validateurs Python et Nix et la disponibilité de `--store-path`. Les écritures du gestionnaire se coordonnent entre elles. Éviter d’éditer simultanément le JSON avec un outil externe qui ignore le verrou. Les opérations Git ne vérifient pas la sûreté du code d’un autre clone ou de ses hooks. La configuration doit rester de confiance.

### Vérifications à refaire sur le poste

- Comparer `framework-config --read-only` à `/run/current-system/etc/framework/settings.json`. Tester une touche dans Kitty seul, dans Zellij puis dans Neovim. Contrôler une petite fenêtre, les accents et le clavier physique dans VirtualBox.
- Avant déploiement, vérifier `videoinfo`, le montage de l’ESP, la place disponible et la présence du chargeur Microsoft. Après un déploiement décidé séparément, contrôler l’affichage natif du Framework, le défilement, le démarrage effectif des deux OS et une génération de secours.
- Vérifier les droits sudo et le canal du poste. Tester la reprise de session, les éventuels profils XDG personnels et les ressources locales sauvegardées. Une réussite de construction ne certifie ni la session graphique ni le matériel.

## Vérifier une génération avec un compte vierge simulé

Depuis la racine du dépôt, choisir l’une de ces commandes, sans sudo.

| Génération | Commande |
|---|---|
| Système démarré | `bash tests/fresh-install.sh` |
| Après `nixos-rebuild build`, avant activation | `bash tests/fresh-install.sh ./result` |

Le script lance Bash avec un environnement vide et un dossier personnel temporaire. Il charge les variables de la génération et limite le `PATH` à son profil système. Il copie les sources des exemples sans les caches, les binaires ni les venv du compte. Il utilise Cargo hors ligne, vérifie Compose sans démarrer le démon et supprime ses fichiers temporaires à la sortie. Un succès se termine par `Fresh profile checks passed`.

Le test lit le nom d’hôte de la génération et rejoue deux connexions dans un répertoire XDG temporaire. Il contrôle la [migration](migration.md#renommage-du-poste) des liens Zellij et Macchina ainsi que la conservation d’un fichier personnel, d’un lien cassé et d’une cible différente sous l’ancien chemin. Un autre profil simule une configuration Macchina personnelle après un retour en arrière.

Il vérifie les outils installés indépendamment des shells de projet. Il contrôle aussi la correspondance entre la classe Kitty et le script de placement de Firefox, le lien de `wallpaper.service` dans la cible Sway, le chemin du fond dans les deux configurations et les déclencheurs du verrouillage. Il ne verrouille pas la session. Après 240 secondes, le script demande l’arrêt de Neovim et lui laisse cinq secondes pour quitter. Le test vérifie les emplacements des points d’arrêt natifs sans exécuter ces programmes sous GDB. Les arrêts réels se testent séparément ci-dessous.

Le même script teste les valeurs Git de la génération, les états de l’invite Bash (succès, erreur, branche, révision détachée, hors dépôt) et deux shells d’une même session simulée. Il vérifie le thème et les options de Neovim, les bascules de diagnostic et de complétion, la restauration du curseur, la priorité d’EditorConfig, les aperçus de définition et la détection Python. Les tests de découverte interceptent les entrées de fzf-lua. Ceux de Codex interceptent les arguments de lancement, sans compte ni réseau, et vérifient le refus des modifications non enregistrées et des changements externes.

Pour contrôler les bibliothèques des shells de projet, lancer `nix-shell --pure --run 'pkg-config --modversion zlib'` dans `examples/c`, avec `openssl` dans `examples/rust` et `sqlite3` dans `examples/python`. Les paquets propres à ces environnements peuvent être téléchargés à la première ouverture.

## Résultats historiques des 12 et 13 décembre 2026

L’[audit initial](audit.md) détaille les mesures et les limites de ces essais. Les corrections suivantes et la nouvelle révision Nixpkgs sont décrites dans le [rapport du 14 décembre](engineering-audit.md). La double construction standard du tableau concerne l’audit initial. Les essais à deux écrans et le changement de résolution ci-dessous proviennent de la mise en place initiale du fond.

| Essai exécuté | Résultat et portée |
|---|---|
| Évaluation NixOS 26.11, révision `c8885d2a398f53541d10ffc942829889bb43c941` | Évaluation sur matériel de test x86-64 à racine tmpfs, sans fichier image local. Nix a récupéré et vérifié le JPEG à la construction. |
| Construction système | Le noyau, l’initrd, le profil logiciel, les unités et le manuel ont été construits. Le banc refuse les sockets Unix nécessaires au générateur parallèle du manuel. Le test a utilisé le même générateur en mode séquentiel, uniquement dans la configuration de test. La dérivation standard a ensuite été construite dans une VM QEMU hors ligne avec le parallélisme du manuel inchangé. Le second appel a retrouvé le même chemin. |
| Options système | Sway actif, Plasma et SDDM désactivés, TTY en US, huit générations GRUB, groupes supplémentaires de `leona` limités à `wheel` et `networkmanager`. Backend de portail GTK par défaut et wlr pour la capture. |
| Terminal | Zellij 0.46.0 reconnaît le KDL de la génération avec `setup --check`. Dans une session vierge, le shell a reçu la saisie et les divisions `s` et `v` ont fonctionné avec le préfixe habituel. Le profil Nix fournit Kitty, Firefox, l'extension Vimium signée, jq, les utilitaires Wayland et les outils de développement. |
| C et C++ | Deux exécutables CMake Debug construits et exécutés, résultat `42`. Neovim a obtenu de clangd une définition, un renommage dans trois fichiers par langage, des suggestions de complétion, des diagnostics après insertion d'une faute et des éditions de formatage. |
| Rust | Le profil neuf fournit Rust 1.99.1 et rust-analyzer sans installation utilisateur. `cargo run --frozen` affiche `42`. Formatage, Clippy, compilation des tests, définition, renommage, complétion, diagnostic et navigation de `println!` vers les sources standard du store validés. |
| Python | Exécution avec le Python système et dans une venv. BasedPyright et Ruff valident les exemples. Les tests couvrent définition, renommage, complétion, diagnostics, formatage et correction d’un import inutilisé. Vérification du choix de l’interpréteur système, d’une `.venv` locale et d’une venv active. |
| Neovim | Chargement des plugins, présence de la commande `:FzfLua`, des dix parseurs et de leurs règles de coloration. Les serveurs Bash, Lua et Nix ont formaté des fichiers réels. Dans la VM, fzf-lua a listé les fichiers source puis rendu la fenêtre initiale. Les raccourcis de complétion sont testés après l’événement `InsertEnter`. |
| Débogage | debugpy a arrêté le programme Python sur `value == 42` avec et sans venv. Inspection de `value`, ouverture et fermeture des panneaux, reprise et fin validées. GDB et rust-gdb répondent au protocole DAP et trouvent les points d’arrêt C, C++ et Rust. Les trois programmes natifs ont aussi atteint leur point d’arrêt conditionnel dans la VM QEMU. La valeur, la ligne, le fichier, les panneaux et la reprise ont été contrôlés. |
| Environnements des projets | Les trois shells purs fournissent leurs bibliothèques et permettent les compilations ou l’exécution. Les tests Neovim passent aussi dans les trois shells ordinaires. |
| Session graphique | VM NixOS sous QEMU hors ligne, Sway en mode headless avec rendu Pixman. Kitty, Zellij, Soteria et Firefox démarrent. Un profil Firefox vierge active Vimium 2.4.2 hors ligne. La connexion TTY réelle, les portails et les périphériques restent à vérifier sur la cible. |
| Fond Mars Express | Démarrage automatique sur deux sorties, passage de 1280 × 720 à 1440 × 960, reprise après arrêt forcé du démon. Les captures avant et après redémarrage du service sont identiques. |
| Verrouillage | Dans la VM, image immobile pendant la saisie et après un mot de passe erroné. Le redémarrage du surveillant conserve le verrou en cours. Session encore ouverte à 590 s, premier relevé verrouillé à 601 s pour le délai de 600 s. Le test du noyau (`pm_test=freezer`) a confirmé la présence du verrou avant le gel et au retour. |

## Vérification de l’IDE

La campagne ci-dessous complète l’[audit initial](audit.md). Les mesures portent sur le profil NixOS x86-64 du banc, avec le même canal épinglé et la même racine temporaire. La configuration active et les générations installées sont restées intactes.

### Ce que les essais couvrent

| Banc | Contrôles effectués |
|---|---|
| Construction Nix | Évaluation de la configuration standard sur matériel de test. L’étape parallèle du manuel échoue sur les sockets Unix du banc. Construction complète avec le générateur du manuel en mode séquentiel dans le seul fichier matériel de test. Un second appel à `nix-build` a retrouvé le même chemin système. |
| Profil vierge, sans interface | `bash tests/fresh-install.sh ./result` a terminé par `Fresh profile checks passed`. Les sélecteurs et dialogues reçoivent des réponses automatisées. Les programmes, serveurs LSP et dépôts temporaires sont réels. |
| Exploration et Git | Création, copie, renommage, déplacement et refus de suppression dans Neo-tree. Indexation puis commit local depuis Lazygit dans son pseudo-terminal. Actualisation d’un fichier modifié sur disque en conservant un autre buffer non enregistré. Retrait et réouverture du même shell de projet. |
| Recherche et refactoring | Remplacements avec captures, casse, UTF-8, type, dossier et exclusions Git. Aperçu d’une correspondance et d’un lot, annulation, blocage sur modification locale ou externe, application en mémoire. Les renommages LSP ont touché trois fichiers en C, C++ et Python, deux en Rust. Un paramètre homonyme est resté intact dans chaque langage. |
| Navigation | Sauts depuis un diagnostic réel dans Trouble et un symbole dans Aerial pour les quatre langages. Vérification des raccourcis, des homonymes dans la barre des fichiers, de la protection à la fermeture et de la conservation des séparations. |
| Lancements et tests | Sélection d’un `launch.json`, arguments, environnement, dossier, tâche préalable, échec de compilation simulé par une commande en erreur, arrêt et relance. Les quatre exemples ont affiché `42`. CTest, Cargo et pytest ont exécuté les trois portées. Un échec volontaire dans chaque cas vérifie le retour à la source ou à la déclaration CTest. |
| Python | Les contrôles pytest séparés utilisent le `nix-shell` du projet avec SQLite. debugpy a arrêté le programme avec et sans venv. Sur le test isolé, un avertissement de fin de l’adaptateur est apparu une fois. Trois répétitions avec contrôle du code de sortie du programme ont atteint la ligne 5, repris et terminé avec le code 0 sans cet avertissement. |
| Débogage natif | Les restrictions de traçage du banc interdisent d’y lancer les programmes sous GDB. Une VM NixOS isolée a atteint les points d’arrêt conditionnels en C, C++ et Rust, inspecté la valeur `42` puis repris les programmes. Les délais ont été allongés sous émulation. |
| Débogage de tests | Dans la VM, `:TestDebug` a atteint la ligne 11 en Rust, puis la ligne 7 en C et C++ après correction de l’environnement GDB. Les trois sessions ont repris et se sont terminées. La première découverte CTest à froid a échoué sous émulation. Le second essai a utilisé `ctest --test-dir build --show-only=json-v1` avant d’ouvrir Neovim. |

**Régression GDB.** Un environnement vide pouvait être transmis comme un tableau JSON que GDB refusait. Neovim omet désormais ce champ quand CTest ou le profil de lancement ne fournit aucune variable. Les assertions de `tests/projects.lua` et `tests/launch.lua` échouent sur la version précédente et passent sur la version corrigée. Elles contrôlent les paramètres de lancement sans exiger de droits de traçage.

**Git dans un dépôt jetable.** Des essais complémentaires avec deux copies et un dépôt nu local ont vérifié le diff de deux blocs, l’indexation d’une seule ligne parmi deux ajouts voisins, le commit de cette ligne, le push, le stash du reste et le pull d’un commit de la seconde copie. Dans un autre dépôt jetable, deux éditions divergentes de la même ligne ont produit un conflit. Le choix du bloc dans Lazygit puis la poursuite de la fusion ont produit un commit à deux parents. Le fichier ouvert dans Neovim a bien été rechargé.

Deux essais supplémentaires ont utilisé des copies des exemples. Le renommage du fichier Rust `answer.rs` en `other.rs` dans Neo-tree a proposé la déclaration de module et l’appel corrigés. Accepter le diff a actualisé le buffer. L’action F401 de Ruff a proposé puis supprimé un import inutilisé.

**Analyse statique.** ShellCheck sur `tests/fresh-install.sh`, Statix sur `modules/editor.nix`, Deadnix sur les deux expressions Nix modifiées et Luacheck sur les 22 fichiers de configuration et de test ont terminé sans erreur. Les deux contrôles de formatage restent en écart avec les [commandes de l’audit](audit.md). `nixfmt --check` signale les deux fichiers Nix et `stylua --check --indent-type Spaces --indent-width 2 config/nvim tests` propose des changements dans 19 fichiers. Le style compact du dépôt a été conservé.

### Terminal et souris

- **Pseudo-terminal sans multiplexeur.** Les séquences SGR envoyées à l’interface de Neovim ont changé le fichier actif, défilé de douze lignes, ouvert un fichier par double clic et redimensionné une séparation. L’arbre est passé de 29 à 38 colonnes après retour au code. Si le premier déplacement reste sans effet, cliquer dans le code avant de saisir la bordure. Le double clic sur un diagnostic injecté dans Trouble a ouvert la ligne 7. Le filtre du buffer a écarté le diagnostic du second fichier et la vue globale a affiché les deux. Le double clic sur la fonction `main` dans Aerial a ouvert la ligne 4. Quatre bascules du terminal ont conservé un seul shell.
- **Sway, Kitty et Zellij dans QEMU.** Un clavier et un pointeur Wayland virtuels ont servi à vérifier l’ouverture de `nvim .`, la bascule de l’arbre, le clic sur un fichier dans la barre et les copies entre Neovim et Wayland dans les deux sens. Les touches Alt avec 1, 3, 4, 5, 6, 7 et 9 ont été distinguées. Les touches de fonction modifiées peuvent arriver sous un autre numéro, voir les [équivalences](shortcuts.md#panneaux-et-fichiers). Sous forte charge, la réponse du terminal à la détection du fond a parfois expiré et des séquences ont été perdues.
- **À vérifier sur la cible.** Tester les touches physiques, les sélections et redimensionnements au pavé tactile, le double clic dans Trouble et Aerial et le presse-papiers avec les autres applications. Les essais de Lazygit ont utilisé le transport Git local. L’authentification auprès d’un hébergeur dépend du compte.

### Mesures au démarrage

Les deux versions ont été mesurées en alternance, en dehors de QEMU, après deux démarrages de chauffe chacune. Pour chaque génération, 21 exécutions de `nvim --headless +qa!` dans un dépôt vide avec un dossier personnel temporaire distinct et le seul profil système dans le `PATH`. Durée de création à la fin du processus avec une horloge monotone, pic RSS relevé avec `wait4`. La taille de fermeture Nix inclut les dépendances du paquet enveloppé de Neovim.

| Mesure | Avant, avec Feishin | Avec l’IDE |
|---|---:|---:|
| Durée médiane | 50,86 ms | 55,96 ms |
| 95e centile | 78,51 ms | 67,56 ms |
| Pic RSS médian | 17 396 Kio | 17 696 Kio |
| Fermeture de Neovim | 573,35 Mio | 576,49 Mio |

L’écart médian est de 5,10 ms et 300 Kio. Cet échantillon ne permet pas de conclure à une amélioration du 95e centile. Ces mesures excluent l’indexation d’un projet, l’ouverture des panneaux et le rendu sur le Framework.

## Rejouer les tests de l'éditeur

Pour isoler un test, ouvrir le dossier correspondant. En C et C++, générer d’abord `build/compile_commands.json` avec les commandes CMake du [guide de développement](development.md). Rust et Python sont prêts dès la connexion. Les modifications du test LSP restent dans le buffer et sont abandonnées à la sortie.

| Répertoire courant | Commande |
|---|---|
| `examples/c` | `nvim --headless main.c '+luafile ../../tests/lsp.lua' +cquit` |
| `examples/c` | `nvim --headless main.cpp '+luafile ../../tests/lsp.lua' +cquit` |
| `examples/rust` | `nvim --headless src/main.rs '+luafile ../../tests/lsp.lua' +cquit` |
| `examples/python` | `nvim --headless main.py '+luafile ../../tests/lsp.lua' +cquit` |

Pour les sessions DAP natives, compiler d’abord en mode Debug selon le guide (`cargo build --frozen` en Rust). Ces essais nécessitent un environnement qui autorise le débogage de ses propres processus. Garder les restrictions de la machine si elle refuse le traçage.

| Répertoire courant | Commande |
|---|---|
| `examples/c` | `nvim --headless main.c '+luafile ../../tests/debug.lua' +cquit` |
| `examples/c` | `nvim --headless main.cpp '+luafile ../../tests/debug.lua' +cquit` |
| `examples/rust` | `nvim --headless src/main.rs '+luafile ../../tests/debug.lua' +cquit` |
| `examples/python` | `nvim --headless main.py '+luafile ../../tests/debug.lua' +cquit` |

`--headless` exécute le vrai Neovim sans terminal interactif. `+luafile` lance les contrôles. Chaque script quitte Neovim après le test. Si Lua ne se charge pas, `+cquit` force une sortie en erreur. Pour vérifier visuellement la liste des références et le sélecteur fzf-lua, suivre le premier exercice du guide puis chercher `doubled` avec `Espace fg`. Pour GDB, reprendre le tableau du guide dans chaque langage et contrôler `Scopes`, `Watches` et la ligne courante.

Pour tester la commande `:TestDebug` sur un cas individuel, réutiliser les répertoires et compilations ci-dessus. En Python, entrer dans le `nix-shell` de l’exemple pour disposer de pytest. Les points d’arrêt correspondent aux lignes des exemples de ce dépôt.

| Répertoire | Commande |
|---|---|
| `examples/c` | `nvim --headless main.c '+luafile ../../tests/debug-test.lua' +cquit` |
| `examples/c` | `nvim --headless main.cpp '+luafile ../../tests/debug-test.lua' +cquit` |
| `examples/rust` | `nvim --headless src/answer.rs '+luafile ../../tests/debug-test.lua' +cquit` |
| `examples/python` | `nvim --headless test_answer.py '+luafile ../../tests/debug-test.lua' +cquit` |

Pour rejouer les essais Run et pytest en conservant les environnements du projet, lancer les commandes suivantes depuis la racine du dépôt. Le script crée le cas volontairement en échec dans un dossier temporaire.

```bash
cd examples/python
nix-shell --run 'python3 -m pytest -q && nvim --headless main.py "+luafile ../../tests/projects.lua" +cquit'
```

## Contrôles dans la session graphique

Utiliser des données de test sans secret. Conserver un shell hors Zellij avec `kitty bash` pour isoler un éventuel conflit de raccourcis.

- **Démarrage.** Vérifier que le premier shell de `dev` affiche Macchina. Diviser le panneau avec `Ctrl+Espace` puis `v` et vérifier que le second ne montre que l’invite. Comparer le résultat de `macchina` et la détection matérielle sur le Framework. Si une ancienne configuration personnelle masque le thème, examiner `ls -l ~/.config/macchina ~/.config/macchina/themes`. Les liens de connexion ne remplacent aucun fichier existant.
- **Navigation.** Ouvrir un exemple dans le panneau gauche puis lancer `:vsplit`. Depuis la fenêtre gauche, deux `Ctrl+l` doivent traverser la séparation Vim puis celle de Zellij. Revenir avec le préfixe puis `h`. Vérifier que `Ctrl+l` reste local à Bash et que le préfixe fonctionne dans les fenêtres de débogage, fzf et Codex. Détacher puis reprendre `dev` depuis le shell séparé.
- **Éditeur.** Chercher `rename` avec `Espace ?` après connexion du serveur. Chercher `DiagnosticToggle` avec `Espace fa`. Sur une erreur, masquer les messages, vérifier la marge, les sauts et `Ctrl+p`. Couper les suggestions avec `Espace tc`, vérifier `Alt+/` en insertion, puis réactiver les deux options. Tester `Shift+F6` et annuler avec `Échap`.
- **Presse-papiers.** Dans un fichier de test, copier avec `yy`, puis avec `v`, un déplacement et `y`. Coller dans Firefox avec `Ctrl+v`. Copier un autre texte dans Firefox et faire `p` dans Neovim. Comparer `"+yy`, `"ayy`, `:registers a +` et `wl-paste`. Dans Kitty, sélectionner avec Shift et la souris puis tester `Ctrl+Shift+c/v`. Dans Zellij, ouvrir le défilement avec le préfixe et `[`, copier avec `V` et `y`, quitter avec `:q`, puis relire avec `wl-paste`.
- **Propriété Wayland.** `unnamedplus` cible le presse-papiers système et laisse les registres nommés disponibles. Dans la VM, `wl-copy` a maintenu les copies de Neovim après fermeture. Une copie appartenant à Firefox a disparu en fermant le navigateur. Coller avant de fermer l’application source. Aucun historique permanent ne collecte le contenu du presse-papiers.
- **Git et Codex.** Dans un dépôt jetable, contrôler `git config --get init.defaultBranch`, `git var GIT_EDITOR` et `git config --get merge.tool`. Vérifier l’édition de commit et la résolution d’un conflit avant de valider la fusion. Pour le test connecté de Codex, choisir un exemple public enregistré et sélectionner quelques lignes avec `V`, puis `Espace ae`. Contrôler le fichier et la plage, lire la proposition et vérifier que le fichier reste inchangé avec `git diff`.

## Feishin et PipeWire

Le test de profil vierge vérifie les deux exécutables, le module PAM du trousseau, les raccourcis et l’absence de lancement automatique dans Sway. En VM QEMU sans carte son, Feishin 1.17.0 a démarré avec le thème clair via `Super+m`. Depuis un autre bureau, le même raccourci a redonné le focus à la fenêtre initiale. Le profil de test `~/.config/feishin` était en mode `0700`. Sur cette première ouverture, Feishin a demandé un redémarrage de l’application pour synchroniser le style de la barre de titre (`window_window_bar_style`).

Lors du premier banc, les quatre touches ont produit les commandes `playerctl` attendues dans les événements Sway. Lors de l’essai dans Feishin, le titre est resté identique. La file ne permettait pas alors de confirmer le passage d’une piste à l’autre. La sortie virtuelle de PipeWire 1.6.12 a restitué un FLAC local de 440 Hz, mesuré sur 144 000 échantillons à 48 kHz avec le moniteur de sortie. Ce contrôle indépendant ne valide ni une connexion au serveur personnel ni les haut-parleurs du Framework. Le trousseau de la VM a été déverrouillé avec le mot de passe du compte de test.

**Premier essai Navidrome de bout en bout.** Un serveur de test lié à la boucle locale de la VM a fourni trois FLAC synthétiques et un compte jetable. Feishin a chargé la bibliothèque. Avec **Save Password**, le profil contenait une entrée chiffrée et la recherche du mot de passe de test en clair est restée négative. Le répertoire du profil était en mode `0700` et le trousseau déverrouillé. Aucune connexion au NAS personnel.

- Avec le moteur **Web**, le temps de lecture avançait et MPRIS indiquait `Playing`, mais les captures du moniteur virtuel restaient silencieuses, même en stéréo. La cause n’a pas été établie.
- Après une pause, **Settings → Playback → Audio player → MPV** a lancé le lecteur fourni par Nixpkgs. PipeWire a reçu le flux de ce processus sur `auto_null`. La capture à 48 kHz a retrouvé la tonalité de 440 Hz sur 720 000 échantillons, avec un pic de 996 en PCM signé 16 bits. Le test utilisait le réglage normal de l’horloge PipeWire. Le moteur reste un choix du profil. Le résultat sous émulation ne prédit pas celui de la carte son physique.

**Nouvel essai du 14 décembre.** Sur trois FLAC synthétiques servis par Navidrome dans une VM isolée, le moniteur PipeWire a mesuré 440 Hz sur les deux canaux avec Web puis avec MPV. Avec deux pistes dans la file, les touches suivante et précédente ont fait passer MPRIS de Tone 1 à Tone 2 puis à Tone 1. Le silence initial n’a pas été reproduit. Web reste le réglage de départ.

Dans Feishin, **Edit Metadata** utilise un fichier local accessible en écriture. Avec Navidrome, un chemin serveur seul ne suffit pas. Si nécessaire, définir la correspondance avec un montage local dans les réglages privés du serveur. Aucun montage ni accès en écriture au NAS n’est configuré ici.

Pour contrôler la lecture sur la machine cible, utiliser un terminal de la session Sway sans `sudo`.

- Après connexion, vérifier que Feishin est fermé. Lancer `Super+m`, passer sur un autre bureau et refaire `Super+m`. La fenêtre initiale doit reprendre le focus. `swaymsg -t get_tree | jq '.. | objects | select(.app_id? == "feishin") | {app_id, shell, focused}'` doit montrer une fenêtre Wayland `xdg_shell` avec le focus.
- Ajouter [le serveur dans Feishin](../README.md#musique-avec-feishin), lancer un album et exécuter `playerctl -l` pour identifier les lecteurs MPRIS disponibles. `playerctl --player=Feishin status` doit passer de `Playing` à `Paused` avec la touche lecture/pause. Tester les deux changements de piste, y compris depuis Firefox.
- Pendant la lecture, `wpctl status` doit afficher un flux audio et une sortie. Comparer les haut-parleurs et le casque. Si le clavier de l’hôte intercepte une touche, essayer directement `playerctl --player=Feishin play-pause`, `previous` ou `next` pour isoler le problème.
- Quitter complètement Feishin puis le rouvrir. Vérifier que le serveur est toujours proposé. Si le mot de passe n’est pas conservé, vérifier **Save Password**, le déverrouillage du trousseau de connexion et la présence de `org.freedesktop.secrets` dans `busctl --user list`. Ne pas publier les fichiers de profil ni les journaux contenant des informations de connexion.

## Vérifier une suggestion sans connexion à Codex

Dans un fichier jetable enregistré, copier une ligne avec `"ayy`, sélectionner une autre ligne avec `V` puis saisir `:CodexPreview a`. Vérifier le diff et annuler avec `q`. Recommencer puis valider avec `Entrée`. Seul le buffer doit changer. Répéter en modifiant le fichier sur disque après ouverture du diff. La proposition doit être refusée.

## Fond et verrouillage

Dans un terminal de la session Sway, sans `sudo`, comparer le chemin renvoyé par `readlink` avec celui de chaque écran dans `awww query`.

```bash
readlink -f /etc/wallpapers/mars-express.jpg
sha256sum /etc/wallpapers/mars-express.jpg
systemctl --user status sway-session.target wallpaper.service swayidle.service
systemd-inhibit --list | grep swayidle
awww query
```

L’empreinte doit correspondre à celle de `modules/session.nix`. Les trois unités doivent être actives. Vérifier la présence de l’inhibiteur de type `delay` pour la veille. L’unité `swaylock.service` ne tourne que pendant le verrouillage. Passer sur un bureau vide avec `Super+8` pour voir le fond sans fenêtre devant. `Super+Tab` ramène au bureau précédent.

- Connecter un écran puis changer sa résolution. Vérifier avec `awww query` que chaque sortie active indique le même JPEG. Vérifier aussi qu’un `swaymsg reload` ne multiplie pas les abonnements aux sorties.
- Verrouiller depuis un bureau occupé avec `Super+Échap`. L’image doit remplir l’écran et rester fixe, sans texte ni cercle pendant la saisie. Taper le mot de passe puis `Entrée` pour retrouver les fenêtres.
- Laisser la session inactive dix minutes et vérifier le même comportement. Un média ou une application qui inhibe la veille peut fausser l’essai.
- Après avoir sauvegardé son travail, lancer `systemctl suspend`. Au réveil, seule l’image doit être visible jusqu’au déverrouillage.

## Première session dans VirtualBox

| Essai | Manipulation et critère |
|---|---|
| Avant de redémarrer | Depuis le clone dans le home, exécuter `sudo nixos-rebuild build -I nixos-config="$PWD/configuration.nix"`. Attendre le succès, puis utiliser `boot` et redémarrer selon le README. Garder la génération KDE. |
| Connexion et secours | TTY1 demande le mot de passe de `leona`. Après connexion, Kitty + Zellij prennent le bureau. Vérifier `Super+Shift+e` puis `Entrée`. TTY1 doit demander une nouvelle connexion. Depuis TTY2, contrôler que `systemctl --user is-active sway-session.target wallpaper.service swayidle.service` affiche trois fois `inactive`. Se reconnecter sur TTY1 pour repartir. TTY2, un shell ouvert dans Kitty et une session SSH éventuelle ne doivent pas lancer Sway. |
| Tiling et apparence | `Super+b` ouvre Firefox à gauche du terminal initial. Fermer Firefox avec `Super+Shift+q` : Kitty reprend toute la surface. Ouvrir Wofi, Mako et une deuxième fenêtre. Vérifier la lisibilité du focus, des menus et du texte sur l'image dans Kitty, Zellij et Neovim. |
| Clipboard et captures | `printf 'framework' \| wl-copy` puis `wl-paste` doit rendre `framework`. Dans Neovim, copier une ligne avec `yy` et la coller dans Firefox. Vérifier aussi le sens inverse. `Shift+Impr. écran` puis `wl-paste --list-types` doit proposer `image/png`. `Super+Impr. écran` doit créer un PNG dans `~/Pictures/Screenshots`. |
| Notifications et polkit | `notify-send Framework Test` envoie une notification temporaire à Mako. Depuis un terminal de la session, `pkexec id` doit ouvrir la demande d'authentification puis afficher l'identité root après validation. |
| Firefox | Dans `about:support`, vérifier « Window Protocol » Wayland, puis `about:policies` et `about:addons` pour Vimium. Essayer un téléchargement, l'ouverture d'un PDF et le sélecteur de fichiers. Tester la lecture Navidrome, le micro et le partage d'un écran sur Discord Web en autorisant uniquement les périphériques voulus. |
| Audio | `wpctl status` liste sorties et entrées. Essayer volume, silence et casque. |
| Docker et récupération | Tester `sudo docker version`, `sudo docker compose version` et `sudo lazydocker`. Vérifier ensuite une fois l'accès à la génération KDE dans GRUB avant de valider la migration. |

## Si une étape coince

- **Écran noir après le mot de passe.** Aller sur TTY2 et lire `journalctl -b -p warning`. Si Sway a quitté, essayer depuis TTY2 `sway -d > ~/sway.log 2>&1`, qui conserve ses diagnostics. Après sa sortie, lire `nvim ~/sway.log`. Vérifier le contrôleur VirtualBox VMSVGA et l'accélération 3D VM arrêtée. À titre d'essai ponctuel sur la VM, `WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1 sway` teste le rendu logiciel. Si Kitty seule échoue, essayer dans un shell de la session Wayland `LIBGL_ALWAYS_SOFTWARE=1 kitty`. Ne conserver les réglages d'invité que sur la VM.
- **Résolution ou presse-papiers hôte/invité.** `swaymsg -t get_outputs` liste sorties et modes réels. Tester le redimensionnement de la fenêtre VirtualBox et le réglage de presse-papiers bidirectionnel. Comparer au test intra-invité `wl-copy` / `wl-paste`. Le partage VirtualBox dépend de sa version, de la session et des Guest Additions. Conserver la configuration d'invité déjà validée dans la VM. Si elle en a besoin, évaluer localement `virtualisation.virtualbox.guest.enable = true;`. Tester le changement dans une nouvelle génération.
- **Fond absent.** Lire `journalctl --user -b -u wallpaper.service`. Le service vérifie que Sway répond avant de lancer awww. Tester `swaymsg -t get_version` puis comparer `systemctl --user show-environment | grep -E '^(SWAYSOCK|WAYLAND_DISPLAY)='` avec les variables du terminal. La session automatique de TTY1 utilise `/etc/sway/config`. En lancement manuel avec un profil personnel, vérifier son inclusion de `/etc/sway/config.d/nixos.conf`. Après activation d'une nouvelle génération, se reconnecter. Pour réappliquer le fond à tous les écrans, lancer `systemctl --user reload wallpaper.service` puis `awww query`.
- **Verrouillage automatique absent.** Utiliser `Super+Échap` avant de quitter l’écran. Consulter `journalctl --user -b -u swayidle.service -u swaylock.service`. Si le raccourci échoue, rester devant la machine et essayer `swaylock --config /etc/framework/swaylock/config` directement depuis un terminal Sway. Un verrou réussi doit cacher les fenêtres et demander le mot de passe à la reprise.
- **Dialogue Polkit absent.** Vérifier `pgrep -af '^soteria$'` et `journalctl -b -u polkit.service`. Une nouvelle connexion doit démarrer un seul agent depuis Sway. Un rechargement de la configuration ne relance pas les commandes `exec`.
- **Partage d'écran ou sélecteur absent.** `echo "$XDG_CURRENT_DESKTOP"` doit inclure `sway`. Dans la session, `systemctl --user status pipewire wireplumber xdg-desktop-portal xdg-desktop-portal-wlr xdg-desktop-portal-gtk` contrôle les services après une demande de partage ou de fichier. Vérifier qu'une configuration personnelle Sway inclut `/etc/sway/config.d/nixos.conf`.
- **Configuration différente du dépôt.** `ls -l ~/.config/kitty/kitty.conf` distingue le fichier personnel du lien déclaratif. `fc-match "Cascadia Mono"` identifie la police choisie. Pour les sites qui imposent leur propre apparence, vérifier aussi leur réglage de thème.
- **Sur le Framework.** Tester capot, seconde sortie vidéo et touches Fn sur le matériel. `brightnessctl -l` liste les contrôleurs exposés, `powerprofilesctl list` les profils disponibles, `nmcli device wifi list` les réseaux visibles. Dans une VM en NAT, l'invité voit en général un adaptateur Ethernet virtuel. Pour du matériel Bluetooth présent, ajouter localement `hardware.bluetooth.enable = true;`, reconstruire et utiliser `bluetoothctl` pour l'appairage. Tester le casque dans `wpctl status`. Les données de batterie et la luminosité dépendent également du matériel présenté.

Le retour depuis GRUB et la restauration du profil de démarrage sont détaillés dans le [README](../README.md). Les essais de disque partagé, de dual boot et de sauvegarde sont réservés au [guide du Framework](migration.md).
