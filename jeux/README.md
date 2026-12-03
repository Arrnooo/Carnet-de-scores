# Bibliothèque de jeux

Chaque fichier `.json` décrit un jeu ; `index.json` est la liste lue par l'application
(*Ajouter un jeu → Bibliothèque en ligne*). Le format est décrit dans [FORMAT.md](FORMAT.md).

## Proposer un jeu

1. Crée `jeux/nom-du-jeu.json` (minuscules, chiffres, tirets) en suivant `FORMAT.md`.
2. Ajoute un champ `description` (160 caractères au plus). Le champ `source` (facultatif) indique
   d'où viennent les règles de score ; quand le barème n'est pas officiel, dis-le.
3. Lance `python3 outils/jeux.py` : il vérifie le jeu et régénère `index.json`.
4. Envoie le tout (le workflow GitHub `Vérifier la bibliothèque de jeux` refait la vérification).

Les champs `description` et `source` sont ignorés par l'application lors de l'ajout.
