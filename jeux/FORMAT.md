# Format d'un jeu (JSON)

Un jeu se décrit par un objet JSON, qu'on importe depuis l'application
(*Accueil → Ajouter un jeu → Importer un jeu*). On peut importer un seul jeu,
une liste `[ {...}, {...} ]` ou `{ "jeux": [ ... ] }` (20 jeux au maximum).

## Champs communs

| Champ | Obligatoire | Description |
|---|---|---|
| `nom` | oui | Nom affiché (40 caractères au plus) |
| `type` | oui | `manches`, `pari` ou `fiche` |
| `min`, `max` | oui | Nombre de joueurs (entiers, `min` ≤ `max`) |
| `sens` | oui | `"haut"` : le plus de points gagne. `"bas"` : le moins de points gagne |
| `aide` | non | Rappel des règles de score affiché pendant la partie |
| `description` | bibliothèque | Une phrase pour la liste (160 caractères au plus), non utilisée dans l'application |
| `source` | non | Origine des règles de score, non utilisée dans l'application |

## Type `manches` : points saisis à chaque manche

| Champ | Description |
|---|---|
| `fin` | `{ "score": 100 }` (fin quand un joueur atteint ce score), `{ "manches": 10 }` ou `{}` (fin libre) |
| `totalManche` | Total fixe des points d'une manche : le dernier score est complété automatiquement |
| `negatif` | `true` si les scores peuvent être négatifs |
| `double` | `true` pour le mécanisme du Skyjo (le joueur qui termine voit son score doublé s'il n'est pas le plus bas) |

```json
{ "nom": "Papayoo", "type": "manches", "min": 3, "max": 8, "sens": "bas",
  "fin": { "manches": 4 }, "totalManche": 250,
  "aide": "250 points par manche." }
```

## Type `pari` : annonce puis plis réalisés (comme Wizard)

`manchesParJoueurs` donne le nombre de manches pour **chaque** nombre de joueurs
entre `min` et `max`. Annonce juste : `bonus` + `parPli` × plis. Sinon : −`malus` × écart.

```json
{ "nom": "Wizard", "type": "pari", "min": 3, "max": 6, "sens": "haut",
  "manchesParJoueurs": { "3": 20, "4": 15, "5": 12, "6": 10 },
  "bonus": 20, "parPli": 10, "malus": 10 }
```

## Type `fiche` : un décompte unique en fin de partie (comme Kingdomino)

`champs` est une liste ; chaque champ a un `id` unique (minuscules, chiffres, `_`),
un `label` et un `type` :

| Type du champ | Calcul | Paramètres |
|---|---|---|
| `produits` | somme de a × b sur plusieurs lignes (ex. cases × couronnes) | `a`, `b` : noms des deux facteurs |
| `bonus` | `points` si la case est cochée | `points` |
| `triangle` | n croix valent n(n+1)/2 points (comme Qwixx) | `max` |
| `nombre` | valeur saisie × `mult` | `mult` (défaut 1, peut être négatif), `max` |

```json
{ "nom": "Kingdomino", "type": "fiche", "min": 2, "max": 4, "sens": "haut",
  "champs": [
    { "id": "dom", "label": "Domaines", "type": "produits", "a": "cases", "b": "couronnes" },
    { "id": "milieu", "label": "Empire du milieu", "type": "bonus", "points": 10 }
  ] }
```

## Limites
Une mécanique qui ne rentre dans aucun de ces types demande de modifier l'application.
Un jeu importé est vérifié avant enregistrement, avec la liste des erreurs. Il est ensuite
synchronisé comme les autres.

## Faire écrire le JSON par une IA
Donne à l'assistant le texte de ce fichier et demande, par exemple :

> Voici le format de jeu de mon application. Cherche les règles de comptage des points de
> « NOM DU JEU » dans les sources officielles, puis écris le JSON correspondant. Dis-moi ce
> que le format ne permet pas de représenter et ce dont tu n'es pas sûr.

Relis toujours le résultat avec la règle du jeu : l'application contrôle la forme du JSON,
pas l'exactitude des règles.
