"""Serveur de synchronisation du Carnet de scores (Python standard, base SQLite)."""
import glob, hmac, json, os, re, sqlite3, sys, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ICI = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("BASE", os.path.join(ICI, "donnees", "carnet.db"))
JETON = os.environ.get("JETON", "")
COLLECTIONS = ("jeux", "joueurs", "parties")
verrou = threading.Lock()

def ouvrir():
    os.makedirs(os.path.dirname(BASE), exist_ok=True)
    c = sqlite3.connect(BASE)
    c.execute("CREATE TABLE IF NOT EXISTS docs(col TEXT,id TEXT,rev INTEGER,data TEXT,PRIMARY KEY(col,id))")
    c.execute("CREATE TABLE IF NOT EXISTS info(cle TEXT PRIMARY KEY,val TEXT)")
    return c

def derniere(c):
    return c.execute("SELECT COALESCE(MAX(rev),0) FROM docs").fetchone()[0]

def ecrire(c, col, ident, data):
    texte = None if data is None else json.dumps(data, ensure_ascii=False, sort_keys=True)
    rev = derniere(c) + 1
    c.execute("INSERT OR REPLACE INTO docs VALUES(?,?,?,?)", (col, ident, rev, texte))

def initialiser():
    c = ouvrir()
    with c:
        if not c.execute("SELECT 1 FROM info WHERE cle='serveur'").fetchone():
            c.execute("INSERT INTO info VALUES('serveur',?)", (uuid.uuid4().hex,))
        # ajoute les jeux nouveaux ; un jeu modifié ou supprimé n'est pas rétabli
        with open(os.path.join(ICI, "jeux.json"), encoding="utf-8") as f:
            for ident, data in json.load(f).items():
                if not c.execute("SELECT 1 FROM docs WHERE col='jeux' AND id=?", (ident,)).fetchone():
                    ecrire(c, "jeux", ident, data)
    c.close()

def valide(m):
    return (isinstance(m, dict) and m.get("col") in COLLECTIONS
            and isinstance(m.get("id"), str) and re.fullmatch(r"[\w.-]{1,100}", m["id"])
            and isinstance(m.get("base"), int)
            and (m.get("data") is None or isinstance(m["data"], dict)))

def synchroniser(demande):
    changements = demande.get("changements", [])
    if not isinstance(changements, list) or not all(map(valide, changements)):
        raise ValueError("demande invalide")
    with verrou:
        c = ouvrir()
        try:
            with c:  # tout ou rien
                serveur = c.execute("SELECT val FROM info WHERE cle='serveur'").fetchone()[0]
                depuis = int(demande.get("depuis", 0))
                if demande.get("serveur") != serveur or depuis > derniere(c):
                    depuis = 0
                conflits = []
                for m in changements:
                    l = c.execute("SELECT rev,data FROM docs WHERE col=? AND id=?", (m["col"], m["id"])).fetchone()
                    actuel = json.loads(l[1]) if l and l[1] else None
                    if l and actuel == m["data"]:
                        continue  # déjà enregistré (réponse précédente perdue)
                    if not l or l[0] == m["base"]:
                        ecrire(c, m["col"], m["id"], m["data"])
                    else:
                        conflits.append({"col": m["col"], "id": m["id"]})
                        depuis = min(depuis, l[0] - 1)  # renvoyer la version du serveur
                docs = [{"col": a, "id": b, "rev": r, "data": json.loads(d) if d else None}
                        for a, b, r, d in c.execute("SELECT col,id,rev,data FROM docs WHERE rev>? ORDER BY rev", (depuis,))]
                return {"serveur": serveur, "rev": derniere(c), "docs": docs, "conflits": conflits}
        finally:
            c.close()

class Requete(BaseHTTPRequestHandler):
    timeout = 30

    def repondre(self, code, corps):
        b = json.dumps(corps).encode()
        self.send_response(code)
        for k, v in (("Content-Type", "application/json"), ("Content-Length", str(len(b))),
                     ("Access-Control-Allow-Origin", "*"),
                     ("Access-Control-Allow-Headers", "Authorization, Content-Type"),
                     ("Access-Control-Allow-Methods", "POST, OPTIONS")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def log_request(self, code="-", size="-"):
        if str(getattr(code, "value", code)) != "200":  # une requête toutes les 5 s : seules les erreurs sont notées
            super().log_request(code, size)

    def do_OPTIONS(self):
        self.repondre(200, {})

    def do_POST(self):
        if self.path != "/sync":
            return self.repondre(404, {"erreur": "adresse inconnue"})
        recu = self.headers.get("Authorization", "").encode()
        if not hmac.compare_digest(recu, ("Bearer " + JETON).encode()):
            return self.repondre(401, {"erreur": "jeton refusé"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 20_000_000:
                raise ValueError("taille")
            self.repondre(200, synchroniser(json.loads(self.rfile.read(n))))
        except (ValueError, TypeError, AttributeError) as e:
            self.repondre(400, {"erreur": str(e)})

def importer(chemin):
    """Importe un fichier JSON {jeux, joueurs, parties} sans écraser l'existant."""
    with open(chemin, encoding="utf-8") as f:
        source = json.load(f)
    c = ouvrir()
    n = 0
    with c:
        # les joueurs prennent l'identifiant dérivé de leur nom, comme dans l'application
        ids = {k: ident_joueur(v["nom"]) for k, v in source.get("joueurs", {}).items()}
        for col in COLLECTIONS:
            for ident, d in source.get(col, {}).items():
                if col == "joueurs":
                    ident = ids[ident]
                if col == "parties":
                    r = lambda j: ids.get(j, j)
                    d["joueurs"] = [r(j) for j in d["joueurs"]]
                    d["gagnants"] = [r(j) for j in d["gagnants"]]
                    for m in d["manches"]:
                        m["pts"] = {r(j): v for j, v in m["pts"].items()}
                        m["in"] = {r(j): v for j, v in m["in"].items()}
                        m["fini"] = r(m.get("fini"))
                if not c.execute("SELECT 1 FROM docs WHERE col=? AND id=?", (col, ident)).fetchone():
                    ecrire(c, col, ident, d)
                    n += 1
    c.close()
    print(n, "éléments importés")

def ident_joueur(nom):
    # identique à la fonction identJoueur de l'application
    return "j-" + "-".join(format(ord(x), "x") for x in nom.strip().lower())[:96]

def sauvegarder(garder=14):
    """Une copie de la base par jour dans le dossier « sauvegardes », à côté de la base (14 conservées)."""
    dossier = os.path.join(os.path.dirname(BASE), "sauvegardes")
    os.makedirs(dossier, exist_ok=True)
    cible = os.path.join(dossier, time.strftime("carnet-%Y-%m-%d.db"))
    if not os.path.exists(cible):
        src = sqlite3.connect(BASE)
        dst = sqlite3.connect(cible + ".tmp")
        try:
            src.backup(dst)  # copie cohérente, même pendant une écriture
        finally:
            dst.close(); src.close()
        os.replace(cible + ".tmp", cible)
    for ancien in sorted(glob.glob(os.path.join(dossier, "carnet-*.db")))[:-garder]:
        os.remove(ancien)

def boucle_sauvegarde():
    while True:
        try:
            sauvegarder()
        except Exception as e:
            print("sauvegarde impossible :", e, file=sys.stderr, flush=True)
        time.sleep(3600)

if __name__ == "__main__":
    initialiser()
    if len(sys.argv) == 3 and sys.argv[1] == "importer":
        importer(sys.argv[2])
    else:
        if len(JETON) < 12 or JETON.startswith("CHANGE"):
            sys.exit("Définis JETON (12 caractères au minimum) dans docker-compose.yml")
        threading.Thread(target=boucle_sauvegarde, daemon=True).start()
        ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8765))), Requete).serve_forever()
