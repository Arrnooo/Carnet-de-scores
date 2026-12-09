#!/bin/bash
# A lancer DANS le conteneur Debian (root). Installe ou met à jour le serveur.
# Depuis un dépôt cloné : bash installer.sh
# Depuis GitHub         : bash installer.sh utilisateur/depot [branche]
set -euo pipefail
ICI=$(cd "$(dirname "$0")" && pwd)
if [ -n "${1:-}" ]; then
  SOURCE=https://raw.githubusercontent.com/$1/${2:-main}
elif [ -f "$ICI/serveur/serveur.py" ]; then
  SOURCE=file://$ICI
else
  echo "Usage : installer.sh utilisateur/depot [branche]"; exit 1
fi
[ "$(id -u)" = 0 ] || { echo "Lance ce script en root."; exit 1; }

apt-get update -qq
apt-get install -y -qq python3 curl ca-certificates >/dev/null

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
for f in serveur.py jeux.json; do
  curl -fsSL "$SOURCE/serveur/$f" -o "$TMP/$f" || { echo "Téléchargement impossible : $SOURCE/serveur/$f (dépôt public ? branche ?)"; exit 1; }
done
python3 -c 'import ast,json,sys; ast.parse(open(sys.argv[1]).read()); json.load(open(sys.argv[2]))' "$TMP/serveur.py" "$TMP/jeux.json"

id carnet >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin carnet
install -d -m 755 /opt/carnet
install -d -o carnet -g carnet /var/lib/carnet
install -m 644 "$TMP/serveur.py" "$TMP/jeux.json" /opt/carnet/

# Le jeton existant est conservé lors d'une mise à jour
if [ ! -f /etc/carnet.env ]; then
  (umask 077; printf 'JETON=%s\nBASE=/var/lib/carnet/carnet.db\n' "$(python3 -c 'import secrets;print(secrets.token_hex(16))')" > /etc/carnet.env)
fi

cat > /etc/systemd/system/carnet.service <<'FIN'
[Unit]
Description=Carnet de scores
After=network.target

[Service]
User=carnet
EnvironmentFile=/etc/carnet.env
ExecStart=/usr/bin/python3 /opt/carnet/serveur.py
Restart=on-failure
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
FIN
systemctl daemon-reload
systemctl enable -q carnet
systemctl restart carnet
sleep 2
systemctl is-active -q carnet || { journalctl -u carnet -n 20 --no-pager; exit 1; }

echo
echo "Serveur actif."
echo "Adresse : http://$(hostname -I | awk '{print $1}'):8765"
grep '^JETON=' /etc/carnet.env
