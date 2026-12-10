# Rapport de vérification du 9 décembre 2026

**Résultat.** La configuration système passe l'évaluation NixOS x86-64. Les environnements C/C++, Python et Rust ont servi à compiler ou exécuter des programmes. La réalisation du système complet, l'installation du chargeur, la connexion graphique et la reprise de veille restent à valider dans la VM ou sur le Framework.

## Périmètre exact

| Élément | Vérification réalisée |
|---|---|
| Version | Annonce de la stable 26.11 publiée le 3 décembre. Archive officielle `26.11.1344.c8885d2a398f`, fichier `.git-revision` vérifié, révision complète `c8885d2a398f53541d10ffc942829889bb43c941`. Ajout et téléchargement réels du canal figé avec `nix-channel`. |
| Évaluation | Nix 2.32.4 installé dans un environnement Debian x86-64 isolé. `nix-instantiate '<nixpkgs/nixos>' -A system` produit `kjdg31g0c93xw3dlkglqqq6833ck75p2-nixos-system-devbook-26.11.1344.c8885d2a398f.drv`. Tous les imports sont chargés. Pour ce test seulement, une copie temporaire utilise une racine tmpfs sans identifiant de disque. Cette dérivation caractérise le banc de test. |
| Construction simulée | `nix-store --realise --dry-run` sur la dérivation finale annonce 365 dérivations à construire et 1 355 chemins à récupérer, soit encore 8 644,83 Mio décompressés avant les constructions locales. Le store de test dispose de 4,9 Gio au total. Absence de périphérique KVM. Pas de réalisation ni de démarrage de l'image complète. Les volumes téléchargés chez toi dépendront du cache. |
| Compilateurs | Shell C réellement ouvert. Compilation et exécution d'un programme C avec zlib 1.4 et d'un programme C++ avec GCC 16.2.0. Profil GCC/Clang construit séparément. `cc` y sélectionne GCC et `clang++` 21.1.8 compile et exécute le même programme C++. |
| Python | Shell Python réellement ouvert. Création d'une venv avec Python 3.14.10, lancement de pip 26.2.2, import de `sqlite3`. La version de SQLite donnée par Python et par pkg-config est 3.54.1. |
| Rust | Rustup 1.29.3 téléchargé par Nix. Compilateur, Cargo et composants installés. Exécutable Rust compilé et lancé. Le fichier du projet sélectionne 1.100.1. `cargo fmt --check`, `cargo clippy -- -D warnings` et `cargo test --offline` réussissent sur le projet minimal. Celui-ci n'a aucun test métier. Version de rust-analyzer vérifiée et sources standard présentes. pkg-config trouve OpenSSL 3.5.9. |
| IDE et applications | Évaluation des dérivations PyCharm 2026.3.0.2, IntelliJ IDEA 2026.3.0.1, RustRover 2026.3.1.1, Toolbox 3.9.1.89198, Firefox 161.0.1 et Discord 1.0.168. Versions issues des métadonnées Nixpkgs. Aucun lancement graphique, téléchargement de CLion par Toolbox, essai de licence ou test d'IdeaVim effectué ici. |
| Docker | Le graphe réel des dépendances de Docker 29.9.3 inclut Compose 5.7.1. Les options évaluées donnent un socket Unix `/run/docker.sock`. Le démon et les conteneurs devront être lancés dans la VM. |
| Bureau et sécurité | Session par défaut évaluée à `plasma`. Power Profiles Daemon actif, TLP et serveur PulseAudio désactivés dans les options, PipeWire configuré. Listes de ports et plages TCP/UDP autorisés vides, SSH serveur désactivé. Groupes supplémentaires de `leona` limités à `wheel` et `networkmanager`. |

La construction des outils testés a utilisé le cache binaire officiel et des constructions locales. Le test ne mesure ni autonomie, ni consommation mémoire de Plasma ou des IDE. Les sources des paquets et leur métadonnée de maintenance ont été consultées. Une liste vide de vulnérabilités déclarées exprime l'état de cette révision, sans garantie d'audit individuel des logiciels.

## Problèmes détectés et corrections livrées

- Les anciens attributs JetBrains rencontrés dans beaucoup d'exemples ont changé en 26.11. Le module utilise les attributs de premier niveau de la branche stable.
- La révision marque CLion 2026.2.4.1 avec deux vulnérabilités. Le sélecteur conserve les contrôles de Nixpkgs et installe Toolbox sur cette révision. CLion corrigé s'installe ensuite par utilisateur. Les autres IDE restent déclaratifs.
- Discord utilise un second paquet propriétaire `discord-unwrapped`. L'essai avec la seule autorisation `discord` échouait. L'autorisation limitée aux noms nécessaires passe maintenant l'évaluation du système, sans autorisation générale des paquets non libres.
- GCC et Clang ont tous deux la priorité 10. Un premier essai avec `lowPrio clang` donnait encore une collision sur `ld.gold`. La version livrée privilégie explicitement GCC. La construction du profil et les deux compilateurs ont été vérifiés après correction.

## Recette sur ta VM

| Quand | Action | Critère de réussite |
|---|---|---|
| Avant activation | Dans le dépôt avec le vrai fichier matériel, appliquer le canal puis lancer `sudo nixos-rebuild build`. | La construction sort avec le code 0. Le système en cours reste utilisable. |
| Première activation | Suivre `test`, `switch` puis le redémarrage du README. | GRUB visible, connexion `leona`, interface anglaise, disposition clavier correcte, réseau et audio disponibles. |
| Bureau | Ouvrir Firefox et Discord depuis le menu. Vérifier micro/casque selon les périphériques transmis à la VM. | Les fenêtres s'ouvrent et la sélection audio fonctionne. |
| IDE | Refaire les essais du guide de développement avec un petit projet par IDE. Tester une complétion, un point d'arrêt C et Rust, un venv PyCharm et le mode normal d'IdeaVim. | Le binaire se lance depuis l'IDE, le débogueur s'arrête sur la ligne attendue, les chemins correspondent au projet. |
| Docker | Exécuter les trois commandes sudo Docker du guide. | Le client joint le démon, Compose affiche sa version et le conteneur de démonstration termine avec succès. |
| Maintenance | `systemctl list-timers nix-gc.timer` affiche les échéances. `journalctl -u nix-gc.service` montre les exécutions déjà passées. | Timer planifié. Le premier lancement peut être ultérieur à l'installation. |
| Retour arrière | Dans la VM, créer un deuxième changement bénin et identifiable, par exemple ajouter une variable sous `environment.variables`, puis refaire `switch`. Démarrer l'ancienne génération depuis GRUB et ouvrir un nouveau terminal. | L'ancien comportement revient. Vérifier qu'un fichier créé dans le home a été conservé. |

**Hypothèses et décisions.** Nouvelle VM x86-64 en UEFI, compte `leona`, clavier français, interfaces anglaises, fuseau Europe/Paris, Plasma Wayland, huit entrées de générations, mises à jour manuelles et Rustup. Le modèle Framework, le disque, les UUID, le chiffrement et les identifiants NAS restent à relever. La veille, le firmware, le dual boot, NTFS, le thème et la restauration NAS relèvent des phases suivantes.

## Sources de référence

- [Annonce officielle](https://nixos.org/blog/announcements/2026/nixos-2611/) et [publication Nixpkgs utilisée](https://releases.nixos.org/nixos/26.11/nixos-26.11.1344.c8885d2a398f/).
- [Module Plasma et applications par défaut](https://github.com/NixOS/nixpkgs/blob/c8885d2a398f53541d10ffc942829889bb43c941/nixos/modules/services/desktop-managers/plasma6.nix), [gestionnaire de connexion](https://github.com/NixOS/nixpkgs/blob/c8885d2a398f53541d10ffc942829889bb43c941/nixos/modules/services/display-managers/plasma-login-manager.nix) et [module GC](https://github.com/NixOS/nixpkgs/blob/c8885d2a398f53541d10ffc942829889bb43c941/nixos/modules/services/misc/nix-gc.nix).
- [CLion et vulnérabilités déclarées](https://github.com/NixOS/nixpkgs/blob/c8885d2a398f53541d10ffc942829889bb43c941/pkgs/by-name/cl/clion/package.nix), [recette Rustup avec adaptation des binaires](https://github.com/NixOS/nixpkgs/blob/c8885d2a398f53541d10ffc942829889bb43c941/pkgs/development/tools/rust/rustup/default.nix) et [plugin Compose dans Docker](https://github.com/NixOS/nixpkgs/blob/c8885d2a398f53541d10ffc942829889bb43c941/pkgs/applications/virtualization/docker/default.nix).
