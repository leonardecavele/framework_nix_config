# Raccourcis

`Super` est la touche Windows du clavier. Dans la VM, vérifier que l'hôte la transmet. `h j k l` signifient gauche, bas, haut, droite. Les combinaisons avec `+` sont simultanées. Les séquences « puis » se tapent dans l'ordre.

## Framework Settings et Framework Config

Dans les [fenêtres graphiques](desktop.md), `Ctrl+f` ou `/` donne accès à la recherche. Utiliser `Tab`, `Maj+Tab`, les flèches ou `j/k` entre contrôles, puis `Entrée` ou `Espace` pour agir. Le texte reste prioritaire dans une saisie. `Échap` annule un dialogue ou demande de fermer. `F5` actualise Settings. Config garde `F2` pour la revue, `F3` pour les actions, `F6` pour les images et `F8` pour la construction. Le bouton carré bascule le plein écran Sway. Dans le sélecteur de projets, `F3` ajoute et `F4` choisit l’éditeur.

**Config → Updates** ou `F3` → **Framework Update** (**System updates** dans le terminal) ouvre [Framework Update](settings.md#framework-update). `F5` relit le statut local sans télécharger. **Check & prepare** lance la recherche. **Review update** ouvre la revue du résultat. Dans le terminal, `Maj+Tab` donne accès aux détails et `Échap` revient à **Overview** après avoir quitté la recherche.

Sur la page des mises à jour, les raccourcis directs `F2`, `F6`, `F8` et le filtre `F4` du terminal sont inactifs. Revenir aux préférences ou choisir explicitement une opération dans `F3`. Depuis Neovim, l’activation immédiate et le retour arrière sont absents de ce menu.

### Vue terminal

`F1` relie la session et la configuration. Dans le panneau quotidien, `r` relit le statut, `j/k` ou les flèches sélectionnent, `Entrée` ouvre, `Échap` revient. Dans **Projects**, saisir directement le filtre, `Ctrl+f` revient au champ, `F3` ajoute un dossier et `F4` choisit l’éditeur. Dans **Framework Config**, `F3 → IdeaVim mappings` montre les actions du brouillon et le statut du lien. Les autres touches du registre sont ci-dessous.

| Contexte | Touches |
|---|---|
| Liste et résultats | `j` / `k` ou flèches, `gg` / `G`, `Ctrl+d` / `Ctrl+u`, `/` puis `Entrée`, `n` / `N` |
| Ouvrir, basculer, revenir | `l` ou `Entrée`, `Espace`, `h` ou `Échap` |
| Focus, aide, fermeture | `Tab` / `Maj+Tab`, `?`, `q` |
| [Enregistrer et appliquer](settings.md#enregistrer-construire-et-publier) | `F2` propose un plan. `F3` ouvre les actions dont **Save only** et les journaux. `F8` construit sans activer. |
| Filtres et aperçus | `F4`, `F6`. Dans le sélecteur, `/` cherche aussi l’auteur, `i` change de rendu dans Kitty. |

Dans le terminal de `:Settings`, les touches sont envoyées à l’application en mode terminal. `F2` y ouvre la revue des changements. Dans un buffer source en mode normal il conserve sa fonction de diagnostic. Sous Zellij, rester en mode verrouillé.

Les tableaux de ce guide indiquent les défauts. `framework-config --section keybindings` affiche les raccourcis enregistrés, les valeurs de la génération active et leurs éventuelles différences. Ajouter `--app sway` ou `--app neovim` pour cibler une application. `--read-only` limite à la consultation. Dans Neovim, `:Settings` ouvre la section de l’éditeur, `:Settings keybindings` édite ses touches et `:Shortcuts` interroge les mappings effectivement chargés, y compris ceux du buffer.

Pour consulter dans Neovim, taper `:Settings! keybindings`. Avec `:Settings!`, la consultation s’ouvre sur les préférences de l’éditeur. `Échap` ferme un dialogue ou quitte la recherche, `q` ferme le panneau depuis la liste. Une consultation ne demande aucune construction.

Utiliser `/` ou `Ctrl+f` pour chercher un nom ou une combinaison, `F4` pour filtrer et `Entrée` pour ouvrir une action. **Record** remplace la combinaison, **Add key** ajoute une alternative. Le terminal peut intercepter une combinaison avant l’enregistrement. Vérifier la casse, en particulier `g` et `G` dans Vim. Saisir les combinaisons avec `Super` dans la section Sway. La saisie accepte jusqu’à six touches ou séquences séparées par des virgules. Vider une action facultative la désactive. `F3` → **Reset one setting** rétablit la valeur déclarée. Pour enregistrer, construire et appliquer, suivre [le guide](settings.md).

| Application | Exemple de saisie |
|---|---|
| Sway | `Super+o, Super+Shift+o`. Saisir manuellement les touches déjà captées par le bureau. |
| Kitty, Zellij | `Ctrl+Shift+p` dans Kitty, `Ctrl+b` pour un préfixe Zellij. Vérifier le mode concerné. |
| Bash | `Alt+r` ou `Ctrl+lettre` pour les actions Readline prises en charge en mode Emacs. |
| Neovim | `<leader>re`, `gd`, `<M-1>`, `<S-F6>`. `<leader>` vaut Espace. Les séquences se saisissent à la main. |

Les doublons configurables qui se chevauchent dans un même mode sont bloqués. Les interceptions probables par Sway, Kitty ou Zellij, les touches Vim usuelles et certains encodages ambigus donnent lieu à un avertissement. Bash et Neovim ne lisent pas simultanément la même entrée. Les touches natives signalées en lecture seule et les commandes internes des panneaux ne sont pas toutes configurables.

Le détecteur ne connaît pas les raccourcis de l’hôte VirtualBox, tous les alias du terminal, les dispositions physiques ou les plugins chargés à la demande. Après déploiement, tester dans une nouvelle session. Vérifier la touche reçue avec `Ctrl+v` puis la combinaison dans Bash, ou `:echo keytrans(getcharstr())` dans Neovim, et examiner `:verbose nmap`. Conserver un accès TTY.

## Sway — fenêtres, écrans et secours

| Action | Touches |
|---|---|
| Ouvrir Kitty / Firefox / le menu Framework | `Super+Entrée` / `Super+b` / `Super+d` |
| Parcourir les tâches | `Super+Maj+d` puis Gauche ou Droite. Haut ouvre les cartes d’une application en cours. |
| Choisir une fenêtre ou un groupe | Gauche, Droite, Entrée. Tab atteint aussi la fermeture individuelle. Échap ferme le sélecteur. |
| Chercher un projet / contrôles rapides | `Super+p` / `Super+i` |
| Basculer entre pavage et flottant | `Super+Maj+Espace` ou bouton près des bureaux |
| Déplacer ou redimensionner | `Super` et glisser avec le bouton gauche ou droit |
| Épingler ou réordonner dans le lanceur | Clic droit, touche Menu ou `Maj+F10` |
| Masquer ou reprendre le terminal flottant | `Super+t` |
| Restaurer un élément du presse-papiers | `Super+Maj+v` |
| Ouvrir Feishin ou rejoindre sa fenêtre | `Super+m` |
| Contrôler Feishin, même depuis un autre bureau | Touches lecture/pause, pause, piste précédente et piste suivante. Sans lecteur ouvert, ces touches ne lancent rien |
| Changer la fenêtre active / déplacer la fenêtre | `Super+h/j/k/l` / ajouter `Shift` |
| Orienter la prochaine séparation horizontalement / verticalement | `Super+g` / `Super+v` |
| Redimensionner | `Super+r`, puis `h/j/k/l`. `Échap` ou `Entrée` termine |
| Aller au bureau 1–9 / y envoyer la fenêtre | `Super+1…9` / ajouter `Shift` |
| Revenir au bureau précédent | `Super+Tab` |
| Écran de gauche/droite / y envoyer le bureau entier | `Super+[` ou `Super+]` / ajouter `Shift` |
| Plein écran temporaire / en sortir | `Super+f` |
| Fermer la fenêtre / recharger Sway | `Super+Shift+q` / `Super+Shift+c` |
| Verrouiller | `Super+Échap`. Seul le fond Mars Express reste visible. Saisir le mot de passe puis valider avec `Entrée`, sans retour visuel. `Échap` efface la saisie |
| Fermer la session automatique et revenir à la connexion de TTY1 | `Super+Shift+e`, puis `Entrée` pour confirmer ou `Échap` pour annuler |
| Console de secours / retour à TTY1 | `Ctrl+Alt+F2` / `Ctrl+Alt+F1` |
| Capture de tous les écrans / sélection dans le presse-papiers | `Impr. écran` / `Shift+Impr. écran` |
| Enregistrer tous les écrans en PNG dans `~/Pictures/Screenshots` | `Super+Impr. écran` |
| Son, micro, luminosité | Touches volume +/−, muet, micro muet et luminosité du clavier |

Sway démarre en tiling. Pour retrouver la disposition Firefox à gauche, terminal à droite et shell en bas à droite, ouvrir Firefox avec `Super+b`, revenir au terminal avec `Super+l`, puis utiliser `Ctrl+Espace` et `s`. Sway échange les fenêtres uniquement lorsque le nouveau Firefox et le Kitty initial forment une paire horizontale. Les autres bureaux et écrans gardent leur disposition.

Le clavier est US en console et sous Wayland. Sous Sway, la touche Alt droite sert de Compose. La presser puis la relâcher, puis taper successivement `'` et `e` pour « é », ou `,` et `c` pour « ç ».

## Kitty, Zellij et Bash

| Couche | Action | Touches ou commande |
|---|---|---|
| Kitty | Copier la sélection / coller | `Ctrl+Shift+c` / `Ctrl+Shift+v` |
| Zellij | Entrer en mode commande | `Ctrl+Espace` (par défaut le clavier va à l'application) |
| Zellij | Ouvrir un panneau à droite / dessous | Préfixe, puis `v` / `s` |
| Zellij | Changer le panneau actif / fermer ce panneau | Préfixe, puis `h/j/k/l` / `x` |
| Zellij | Lire et copier l’historique du panneau | Préfixe, puis `[`. Dans Neovim, `/` cherche, `v` ou `V` sélectionne, `y` copie et `:q` revient au panneau |
| Zellij | Agrandir / réduire | Préfixe, puis `+` / `-`. Répéter puis `Échap` |
| Zellij | Nouvel onglet / suivant / précédent | Préfixe, puis `t` / `n` / `p` |
| Zellij | Détacher / reprendre depuis un shell hors Zellij | Préfixe, puis `d` / `zellij attach dev` |
| Bash | Historique Atuin local (fzf si désactivé) / insérer un chemin | `Ctrl+r` / `Ctrl+t` |
| Bash | Compléter / interrompre la commande courante | `Tab` / `Ctrl+c` |

La fenêtre initiale reprend la session nommée `dev`. Kitty reste le terminal de bureau. Zellij démarre directement sur le shell, sans assistant d’intégration, notes de version ni astuces au premier plan. `zellij list-sessions` affiche les sessions. Depuis un shell hors Zellij, `zellij --session projet --new-session-with-layout dev` crée une session avec le layout de développement à deux colonnes. Depuis un panneau actif, la commande `kitty zellij --session projet --new-session-with-layout dev` ouvre directement la nouvelle fenêtre. `kitty bash` ouvre un shell séparé sans multiplexeur. Après redémarrage, la sérialisation peut restaurer la disposition. Les processus interrompus par un redémarrage doivent être relancés.

Pour sélectionner directement dans Kitty au-dessus de Zellij, maintenir `Shift` pendant le glisser, puis `Ctrl+Shift+c`. La copie dans l’historique fonctionne entièrement au clavier. L’éditeur y ouvre un instantané du texte affiché et de l’historique conservé. Un programme plein écran peut utiliser un écran alternatif.

Dans Bash, le nombre avant le nom du compte est le code de sortie, vert pour zéro, rouge sinon. La branche disparaît hors dépôt. Une révision détachée affiche `(HEAD@hash)`. Macchina se lance au premier nouveau shell interactif de `dev` par socket Sway. Une reprise sans nouveau shell ne réimprime rien. `macchina` affiche à nouveau le résumé. La présence du GPU ou de la batterie dépend de leur détection.

La barre compacte présente les onglets. Pour l'heure, utiliser `date +%R`. Pour le réseau, `nmcli device status` affiche interfaces et connexions et `nmtui` ouvre la gestion interactive. Sur le portable, `cat /sys/class/power_supply/BAT*/capacity` affiche le pourcentage de chaque batterie détectée. `btop` affiche CPU, mémoire, disques et processus.

## Neovim

`Espace` est le Leader en mode normal. `Échap` quitte le mode insertion. La souris est active pour le clic, le défilement, la sélection et le redimensionnement. Les flèches restent désactivées en mode normal, insertion et visuel. Utiliser `h j k l` en mode normal. Les flèches des applications dans un terminal intégré restent disponibles.

`Espace ?` ou `:Shortcuts` filtre les touches par mode, catégorie, touche ou description. Essayer `LSP rename` dans un fichier dont le serveur est attaché. Les modes sont normal (`n`), insertion (`i`), visuel (`x`), terminal (`t`), attente d’opérateur (`o`) et ligne de commande (`c`). Les raccourcis locaux priment sur les globaux. Les mappings de Blink apparaissent après la première insertion. Une sélection de commandes Vim natives complète les raccourcis détectés. Le sélecteur est consultatif.

`Espace fa` ou `:Actions` ouvre la liste des commandes Ex de fzf-lua. Chercher par exemple `DiagnosticToggle`. `Échap` annule.

| Action | Touches |
|---|---|
| Fermer la fenêtre courante / changer de fenêtre | `Ctrl+w q` ou `:q` / `Ctrl+w h/j/k/l` |
| Changer de fenêtre puis de panneau Zellij au bord | `Ctrl+h/j/k/l` en mode normal dans Zellij |
| Définition / déclaration / implémentations / références | `gd` / `gD` / `gri` / `grr` ou `Alt+F7` |
| Prévisualiser la première définition / refermer | `Alt+f` ou `Espace pd`, puis répéter |
| Lire le diagnostic de la ligne | `Ctrl+p` en mode normal |
| Afficher ou masquer le texte des diagnostics | `Espace td` ou `:DiagnosticToggle` |
| Activer ou couper les suggestions automatiques | `Espace tc` ou `:CompletionToggle` |
| Afficher le chemin de Python | `Espace pi` ou `:PythonInfo` |
| Retour après un saut / avancer | `Ctrl+o` / `Ctrl+i` |
| Documentation / signature en mode insertion | `K` / `Ctrl+s` |
| Choisir une suggestion / l'accepter | En insertion, `Ctrl+n` ou `Ctrl+p`, puis `Ctrl+y` |
| Ouvrir manuellement la complétion | En insertion, `Alt+/` |
| Renommer un symbole / afficher les actions du serveur | `Espace rn` ou `Shift+F6` / `Espace ca` ou `Alt+Entrée` |
| Formater / diagnostic suivant ou précédent | `Espace fm` / `]d` ou `F2`, `[d` ou `Shift+F2` |
| Rechercher un fichier / du texte / un buffer / un symbole du projet | `Espace ff` / `Espace fg` / `Espace fb` / `Espace fs` |
| Copier une ligne / coller depuis le presse-papiers système | `yy` / `p`, registre explicite `"+` |
| Inspecter les modifications Git proches | `:Gitsigns preview_hunk` |
| Point d'arrêt / point d'arrêt conditionnel | `Espace db` / `Espace dB` |
| Démarrer ou continuer / pas en avant / entrer / sortir | `F5` / `F10` / `F11` / `F12` |
| Inspecter une expression / panneaux / pause / terminer | `Espace de` / `Espace du` / `Espace dp` / `Espace dq` |
| Codex / expliquer / proposer une correction | `Espace ac` / `Espace ae` / `Espace af` |
| Proposer la documentation / relire | `Espace ad` / `Espace ar` |
| [Prévisualiser une proposition Codex](development.md#codex-dans-neovim) | Copier le code avec `"ay`, sélectionner la cible avec `V`, saisir `:CodexPreview a`. `Entrée` applique en mémoire, `q` annule |
| Quitter le mode terminal de Neovim sans arrêter le processus | `Ctrl+\` puis `Ctrl+n`. Revenir avec `i` |

### Panneaux et fichiers

| Action | Touche dans Kitty | Autre accès |
|---|---|---|
| Projet, à gauche | `Alt+1` | `Espace op` ou `:Project` |
| Résultats quickfix, usages et remplacements | `Alt+3` | `Espace of` ou `:FindResults` |
| Sortie Run | `Alt+4` | `Espace ro` ou `:RunPanel` |
| Débogueur | `Alt+5` | `Espace du` |
| Problèmes reçus / buffer seulement | `Alt+6` / `Espace ob` | `Espace ow` ou `:Problems` / `:BufferProblems` |
| Structure, à droite | `Alt+7` | `Espace os` ou `:Structure` |
| Git, index et commit | `Alt+9` | `Espace gg` ou `:GitPanel` |
| Shell du projet | `Alt+F12` | `Espace ot` ou `:Terminal` |
| Masquer les outils en gardant les séparations du code | `Espace oz` | `:FocusCode` |
| Fichier précédent / suivant / fermer si enregistré | `[b` / `]b` / `Espace bd` | Clic gauche pour choisir, clic milieu pour fermer |
| Exécuter / déboguer une configuration | `Shift+F10` / `Shift+F9` | `Espace rr` / `Espace rd` ou `:RunProject` / `:DebugProject` |
| Arrêter / relancer Run | `Espace rq` / `Espace rR` | `:RunStop` / `:RunRestart` |
| Relancer le débogueur | `Espace dR` | `:DebugRestart` |
| Test proche / fichier / suite | `Espace tn` / `Espace tf` / `Espace ta` | `:TestNearest` / `:TestFile` / `:TestSuite` |
| Résultats des tests / déboguer le test proche | `Espace tr` / `Espace tD` | `:TestResults` / `:TestDebug` |
| Remplacer dans le projet | `Espace fr` | `:ProjectReplace` |
| Actions de refactoring / imports et corrections globales | `Espace cr` / `Espace ci` | `Espace ca` pour toutes les actions au curseur ou sur la sélection |

Répéter la commande d’un panneau pour le masquer. Dans un terminal, `Ctrl+\` puis `Ctrl+n` rend la main au mode normal. Le shell et Lazygit continuent pendant que leur panneau est masqué. Quitter avec `exit` et `q` respectivement.

| Contexte | Touches locales |
|---|---|
| Neo-tree | `Entrée`, `l` ou double clic pour ouvrir, `h` pour replier, `s/S` pour séparer verticalement/horizontalement. `a/A` crée fichier/dossier, `r/m/c/d` renomme, déplace, copie ou demande confirmation avant suppression. `H` révèle les fichiers cachés, `R` actualise, `?` affiche l’aide. |
| Trouble et Aerial | `Entrée` ou double clic sur un diagnostic ou un symbole pour sauter au code. |
| Résultats du remplacement | `Entrée` visite la source. `r` propose la correspondance courante ou les lignes sélectionnées en visuel. `R` propose la liste entière. |
| Aperçu du diff | `Entrée` applique aux buffers. `q` ou `Échap` annule. Relire les fichiers avant de les enregistrer. |
| Tests | `Entrée` suit un emplacement dans la sortie, `]e` passe au prochain, `q` masque les résultats. |
| Lazygit | `Espace` indexe le fichier, `Entrée` ouvre le diff, `a` y active la sélection ligne par ligne, `Espace` indexe la sélection, `c` prépare un commit, `?` donne les commandes du panneau actif. |

### Quelle application reçoit la touche ?

| Combinaison | Comportement et raison du choix |
|---|---|
| `Super` et `Ctrl+Espace` | Sway prend les combinaisons configurées avec Super. Zellij verrouillé intercepte seulement son préfixe. Dans Bash sous Zellij, ce préfixe prend donc la place de la marque Readline. |
| `Ctrl+h/j/k/l` | En mode normal sous Zellij uniquement, la navigation remplace les mouvements natifs, la saisie des digrammes et le rafraîchissement. `:redraw!` rafraîchit. Depuis Bash, fzf, le terminal Codex ou le REPL, utiliser le préfixe Zellij puis la direction. Les touches de Readline restent locales, notamment `Ctrl+k` pour couper jusqu’à la fin et `Ctrl+l` pour nettoyer l’écran. Blink prend `Ctrl+k` en insertion pour la signature. |
| `Ctrl+p`, `Ctrl+b`, `Ctrl+f` | En mode normal, diagnostic, page précédente et page suivante. En insertion, Blink sélectionne la suggestion précédente ou fait défiler la documentation. Dans Bash, historique précédent, caractère précédent et caractère suivant. `Alt+f` reste le mot suivant dans Bash. |
| `Ctrl+q` | Conserve le mode bloc de Vim quand la touche lui parvient. Le contrôle de flux du terminal peut aussi l’intercepter. Utiliser `K` pour la documentation et `Ctrl+w q` pour fermer. |
| `Ctrl+Shift+n/f/a`, `Ctrl+Alt+b/l` | Les variantes avec Shift peuvent être absorbées par Kitty ou revenir comme un simple Ctrl selon le terminal. Les combinaisons Alt dépendent aussi du clavier. Garder `Espace ff/fg/fa`, `gri` et `Espace fm`. Dans Firefox, les raccourcis du navigateur restent indépendants. |
| `Shift+F2`, `Shift+F6`, `Alt+F7` | La chaîne Kitty → Zellij 0.46 → Neovim a transmis `F14`, `F18` et `F55`. Ces trois équivalents sont reconnus sous Zellij. En cas d’interception par l’hôte, garder les commandes Vim du tableau. |
| `Alt+1/3/4/5/6/7/9`, `Shift+F9/F10`, `Alt+F12` | En mode normal. Zellij verrouillé transmet les chiffres avec Alt. Les trois touches de fonction arrivent aussi sous les formes `F21`, `F22` et `F60`. Laisser à Vim le temps de recevoir la séquence Échap sous charge. En cas d’interception par l’hôte, utiliser les variantes avec Espace. |
| `Ctrl+k`, `Ctrl+Tab`, `Ctrl+Shift+r`, `Ctrl+Shift+a` | Aucun nouveau raccourci ici. Préserver la navigation verticale, `Tab` / `Ctrl+i`, le rétablissement `Ctrl+r` et l’incrémentation `Ctrl+a` quand le terminal ne distingue pas Shift. Utiliser `Espace gg`, `]b`, `Espace fr`, `Espace fa`. Les commandes Codex restent sous `Espace a`. |
| `F5`, `F10` à `F12` | Le débogueur les reçoit en mode normal. En mode terminal, l’application intégrée garde le clavier. Dans Firefox, Vimium ou la barre d’adresse, les touches ne traversent pas Kitty. |

## Autres applications

- **Firefox et Vimium.** `f` suit un lien au clavier, `F` l'ouvre dans un onglet, `j/k` font défiler, `?` montre l'aide. Dans un champ de texte ou sur une page interne protégée, Firefox conserve ses raccourcis. `Ctrl+l` sélectionne l'adresse. Vérifier l'extension dans `about:addons`.
- **Yazi.** `yazi` ouvre le dossier courant, `h/l` remontent ou entrent, `j/k` sélectionnent, `o` ouvre, `O` propose un programme. La touche `z` recherche via fzf. `F1` ouvre l'aide. Pour modifier un fichier texte utiliser l'ouvreur d'édition, qui hérite de `$EDITOR`. Tester l'aperçu d'images aussi dans `kitty bash` pour isoler les différences de protocole d'image avec Zellij.
- **Lazygit.** Lancer `lazygit` à la racine d'un projet. `?` liste les commandes et `e` ouvre le fichier sélectionné dans l'éditeur configuré.
- **Lazydocker.** `sudo lazydocker` ouvre l'interface avec les mêmes droits que `sudo docker`. `?` affiche ses commandes. Utiliser `q` pour quitter les interfaces de monitoring.
