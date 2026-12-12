# Raccourcis

`Super` est la touche Windows du clavier. Dans la VM, vérifier que l'hôte la transmet. `h j k l` signifient gauche, bas, haut, droite. Les combinaisons avec `+` sont simultanées. Les séquences « puis » se tapent dans l'ordre.

## Sway — fenêtres, écrans et secours

| Action | Touches |
|---|---|
| Ouvrir Kitty / Firefox / la recherche d'applications Wofi | `Super+Entrée` / `Super+b` / `Super+d` |
| Changer la fenêtre active / déplacer la fenêtre | `Super+h/j/k/l` / ajouter `Shift` |
| Orienter la prochaine séparation horizontalement / verticalement | `Super+g` / `Super+v` |
| Redimensionner | `Super+r`, puis `h/j/k/l`. `Échap` ou `Entrée` termine |
| Aller au bureau 1–9 / y envoyer la fenêtre | `Super+1…9` / ajouter `Shift` |
| Revenir au bureau précédent | `Super+Tab` |
| Écran de gauche/droite / y envoyer le bureau entier | `Super+[` ou `Super+]` / ajouter `Shift` |
| Plein écran temporaire / en sortir | `Super+f` |
| Fermer la fenêtre / recharger Sway | `Super+Shift+q` / `Super+Shift+c` |
| Verrouiller | `Super+Échap`. Seul le fond Mars Express reste visible. Saisir le mot de passe puis valider avec `Entrée`, sans retour visuel. `Échap` efface la saisie |
| Quitter vers TTY1 | `Super+Shift+e`, puis `Entrée` pour confirmer ou `Échap` pour annuler |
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
| Zellij | Agrandir / réduire | Préfixe, puis `+` / `-` ; répéter puis `Échap` |
| Zellij | Nouvel onglet / suivant / précédent | Préfixe, puis `t` / `n` / `p` |
| Zellij | Détacher / reprendre depuis un shell hors Zellij | Préfixe, puis `d` / `zellij attach dev` |
| Bash | Rechercher dans l'historique / insérer un chemin | `Ctrl+r` / `Ctrl+t` |
| Bash | Compléter / interrompre la commande courante | `Tab` / `Ctrl+c` |

La fenêtre initiale reprend la session nommée `dev`. Kitty reste le terminal de bureau. Zellij démarre directement sur le shell, sans assistant d’intégration, notes de version ni astuces au premier plan. `zellij list-sessions` affiche les sessions. Depuis un shell hors Zellij, `zellij --session projet --new-session-with-layout dev` crée une session avec le layout de développement à deux colonnes. Depuis un panneau actif, la commande `kitty zellij --session projet --new-session-with-layout dev` ouvre directement la nouvelle fenêtre. `kitty bash` ouvre un shell séparé sans multiplexeur. Après redémarrage, la sérialisation peut restaurer la disposition. Les processus interrompus par un redémarrage doivent être relancés.

La barre compacte présente les onglets. Pour l'heure, utiliser `date +%R`. Pour le réseau, `nmcli device status` affiche interfaces et connexions et `nmtui` ouvre la gestion interactive. Sur le portable, `cat /sys/class/power_supply/BAT*/capacity` affiche le pourcentage de chaque batterie détectée. `btop` affiche CPU, mémoire, disques et processus.

## Neovim

`Espace` est le Leader en mode normal. `Échap` quitte le mode insertion. Les fenêtres de l'éditeur conservent le préfixe Vim `Ctrl+w`.

| Action | Touches |
|---|---|
| Définition / déclaration / implémentations / références | `gd` / `gD` / `gri` / `grr` |
| Retour après un saut / avancer | `Ctrl+o` / `Ctrl+i` |
| Documentation / signature en mode insertion | `K` / `Ctrl+s` |
| Choisir une suggestion / l'accepter | En insertion, `Ctrl+n` ou `Ctrl+p`, puis `Ctrl+y` |
| Ouvrir manuellement la complétion | En insertion, `Alt+/` |
| Renommer un symbole / afficher les actions du serveur | `Espace rn` / `Espace ca` |
| Formater / diagnostic suivant ou précédent | `Espace fm` / `]d` ou `[d` |
| Rechercher un fichier / du texte / un buffer / un symbole du projet | `Espace ff` / `Espace fg` / `Espace fb` / `Espace fs` |
| Copier une ligne / coller depuis le presse-papiers système | `yy` / `p`, registre explicite `"+` |
| Inspecter les modifications Git proches | `:Gitsigns preview_hunk` |
| Point d'arrêt / point d'arrêt conditionnel | `Espace db` / `Espace dB` |
| Démarrer ou continuer / pas en avant / entrer / sortir | `F5` / `F10` / `F11` / `F12` |
| Inspecter une expression / panneaux / pause / terminer | `Espace de` / `Espace du` / `Espace dp` / `Espace dq` |

## Autres applications

- **Firefox et Vimium.** `f` suit un lien au clavier, `F` l'ouvre dans un onglet, `j/k` font défiler, `?` montre l'aide. Dans un champ de texte ou sur une page interne protégée, Firefox conserve ses raccourcis. `Ctrl+l` sélectionne l'adresse. Vérifier l'extension dans `about:addons`.
- **Yazi.** `yazi` ouvre le dossier courant, `h/l` remontent ou entrent, `j/k` sélectionnent, `o` ouvre, `O` propose un programme. La touche `z` recherche via fzf. `F1` ouvre l'aide. Pour modifier un fichier texte utiliser l'ouvreur d'édition, qui hérite de `$EDITOR`. Tester l'aperçu d'images aussi dans `kitty bash` pour isoler les différences de protocole d'image avec Zellij.
- **Lazygit.** Lancer `lazygit` à la racine d'un projet. `?` liste les commandes et `e` ouvre le fichier sélectionné dans l'éditeur configuré.
- **Lazydocker.** `sudo lazydocker` ouvre l'interface avec les mêmes droits que `sudo docker`. `?` affiche ses commandes. Utiliser `q` pour quitter les interfaces de monitoring.
