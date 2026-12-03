#!/usr/bin/env python3
"""Vérifie les jeux de la bibliothèque et génère jeux/index.json.

    python3 outils/jeux.py            # régénère jeux/index.json
    python3 outils/jeux.py --verifier # vérifie sans rien écrire (utilisé par GitHub Actions)

Les règles de validation reproduisent celles de l'application (docs/index.html, validerJeu).
"""
import json, re, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "jeux"


def ent(v, a, b):
    return isinstance(v, int) and not isinstance(v, bool) and a <= v <= b


def txt(v, n):
    return isinstance(v, str) and 0 < len(v.strip()) and len(v) <= n


def valider(o):
    e = []
    if not isinstance(o, dict):
        return ["un jeu doit être un objet JSON"]
    if not txt(o.get("nom"), 40): e.append("nom : 1 à 40 caractères")
    if o.get("type") not in ("manches", "pari", "fiche"): e.append("type : manches, pari ou fiche")
    mn, mx = o.get("min"), o.get("max")
    if not (ent(mn, 1, 50) and ent(mx, 1, 50) and mn <= mx): e.append("min/max : entiers 1 à 50, min <= max")
    if o.get("sens") not in ("haut", "bas"): e.append("sens : haut ou bas")
    if "aide" in o and not (isinstance(o["aide"], str) and len(o["aide"]) <= 600): e.append("aide : 600 caractères au plus")
    if "description" in o and not txt(o["description"], 160): e.append("description : 1 à 160 caractères")
    if "source" in o and not txt(o["source"], 400): e.append("source : 1 à 400 caractères")
    t = o.get("type")
    if t == "manches":
        f = o.get("fin") if isinstance(o.get("fin"), dict) else {}
        if len(f) > 1 or any(k not in ("score", "manches") or not ent(v, 1, 100000) for k, v in f.items()):
            e.append('fin : {} ou {"score": N} ou {"manches": N}')
        if o.get("totalManche") is not None and not ent(o["totalManche"], 1, 100000): e.append("totalManche : entier positif")
        for k in ("negatif", "double"):
            if o.get(k) is not None and not isinstance(o[k], bool): e.append(f"{k} : true ou false")
    elif t == "pari":
        m = o.get("manchesParJoueurs")
        if not isinstance(m, dict): e.append("manchesParJoueurs : objet attendu")
        elif ent(mn, 1, 50) and ent(mx, 1, 50):
            for n in range(mn, mx + 1):
                if not ent(m.get(str(n)), 1, 200): e.append(f"manchesParJoueurs : manque {n} joueur(s)")
        for k in ("bonus", "parPli", "malus"):
            if not ent(o.get(k), 0, 1000): e.append(f"{k} : entier de 0 à 1000")
    elif t == "fiche":
        c = o.get("champs")
        if not (isinstance(c, list) and 1 <= len(c) <= 30): e.append("champs : liste de 1 à 30 éléments")
        vus = set()
        for i, x in enumerate(c if isinstance(c, list) else []):
            p = f"champs[{i}] : "
            if not isinstance(x, dict): e.append(p + "objet attendu"); continue
            if not (isinstance(x.get("id"), str) and re.fullmatch(r"[a-z0-9_]{1,30}", x["id"]) and x["id"] not in vus): e.append(p + "id unique en minuscules")
            vus.add(x.get("id"))
            if not txt(x.get("label"), 60): e.append(p + "label : 1 à 60 caractères")
            ty = x.get("type")
            if ty == "produits":
                if not (txt(x.get("a"), 30) and txt(x.get("b"), 30)): e.append(p + "a et b : textes")
            elif ty == "bonus":
                if not (ent(x.get("points"), -100000, 100000)): e.append(p + "points : entier")
            elif ty == "triangle":
                if not ent(x.get("max"), 1, 100): e.append(p + "max : 1 à 100")
            elif ty == "nombre":
                if x.get("mult") is not None and not ent(x["mult"], -10000, 10000): e.append(p + "mult : entier")
                if x.get("max") is not None and not ent(x["max"], 1, 100000): e.append(p + "max : entier positif")
            else:
                e.append(p + "type : produits, bonus, triangle ou nombre")
    return e


def construire():
    erreurs, jeux = [], []
    for f in sorted(DOSSIER.glob("*.json")):
        if f.name == "index.json":
            continue
        try:
            o = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as x:
            erreurs.append(f"{f.name} : JSON illisible ({x})"); continue
        if not re.fullmatch(r"[a-z0-9-]+\.json", f.name): erreurs.append(f"{f.name} : nom de fichier en minuscules, chiffres et tirets")
        if not txt(o.get("description") if isinstance(o, dict) else None, 160): erreurs.append(f"{f.name} : « description » obligatoire dans la bibliothèque (160 caractères au plus)")
        erreurs += [f"{f.name} : {m}" for m in valider(o)]
        if isinstance(o, dict) and not erreurs:
            jeux.append({"nom": o["nom"], "fichier": f.name, "min": o["min"], "max": o["max"], "description": o["description"]})
    noms = [j["nom"].lower() for j in jeux]
    erreurs += [f"nom en double : {n}" for n in set(noms) if noms.count(n) > 1]
    jeux.sort(key=lambda j: j["nom"].lower())
    return erreurs, {"format": "carnet-de-scores-bibliotheque", "version": 1, "jeux": jeux}


def main():
    erreurs, index = construire()
    if erreurs:
        print("\n".join("ERREUR " + m for m in erreurs)); return 1
    texte = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    cible = DOSSIER / "index.json"
    if "--verifier" in sys.argv:
        if not cible.exists() or cible.read_text(encoding="utf-8") != texte:
            print("ERREUR jeux/index.json n'est pas à jour : lance python3 outils/jeux.py"); return 1
        print(f"OK : {len(index['jeux'])} jeux valides, index à jour"); return 0
    cible.write_text(texte, encoding="utf-8")
    print(f"index.json généré : {len(index['jeux'])} jeux"); return 0


sys.exit(main())
