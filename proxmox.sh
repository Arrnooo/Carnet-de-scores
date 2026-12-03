#!/bin/bash
# A lancer dans le Shell du nœud Proxmox (root). Crée le conteneur et installe le serveur.
# Usage : bash proxmox.sh utilisateur/depot [branche]
set -euo pipefail
DEPOT=${1:?Usage : proxmox.sh utilisateur/depot [branche]}
BRANCHE=${2:-main}
command -v pct >/dev/null || { echo "À lancer sur le nœud Proxmox."; exit 1; }

demander() { local r; read -rp "$1 [$2] : " r; echo "${r:-$2}"; }
CTID=$(demander "Numéro du conteneur" "$(pvesh get /cluster/nextid)")
if pct status "$CTID" >/dev/null 2>&1 || qm status "$CTID" >/dev/null 2>&1; then echo "Le numéro $CTID est déjà utilisé."; exit 1; fi
read -rp "IP libre du conteneur avec masque (ex. 192.168.1.50/24) : " IP
[[ $IP =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}/[0-9]{1,2}$ ]] || { echo "Format d'IP invalide."; exit 1; }
GW=$(demander "Passerelle (IP de la box)" "$(ip route | awk '/^default/{print $3; exit}')")
PONT=$(demander "Pont réseau" vmbr0)
echo "Stockages possibles pour le disque :"; pvesm status --content rootdir | awk 'NR>1{print "  "$1}'
DISQUE=$(demander "Stockage du disque" local-lvm)
MODELES=$(demander "Stockage des modèles" local)
read -rp "Créer le conteneur $CTID en $IP ? (o/N) : " OK
[ "$OK" = o ] || exit 0

pveam update >/dev/null
MODELE=$(pveam available --section system | awk '$2 ~ /^debian-1[23]-standard/{print $2}' | grep "_$(dpkg --print-architecture)[.]" | sort -V | tail -1)
[ -n "$MODELE" ] || { echo "Aucun modèle Debian 12 ou 13 trouvé."; exit 1; }
pveam list "$MODELES" | grep -q "$MODELE" || pveam download "$MODELES" "$MODELE"

pct create "$CTID" "$MODELES:vztmpl/$MODELE" --hostname carnet --unprivileged 1 --features nesting=1 \
  --cores 1 --memory 256 --rootfs "$DISQUE:4" --net0 "name=eth0,bridge=$PONT,ip=$IP,gw=$GW" --onboot 1
pct start "$CTID"

echo "Attente du réseau…"
for i in $(seq 30); do pct exec "$CTID" -- getent hosts raw.githubusercontent.com >/dev/null 2>&1 && break
  [ "$i" = 30 ] && { echo "Le conteneur $CTID n'a pas accès à Internet : vérifie IP, passerelle et DNS."; exit 1; }; sleep 2; done

TMP=$(mktemp); trap 'rm -f "$TMP"' EXIT
curl -fsSL "https://raw.githubusercontent.com/$DEPOT/$BRANCHE/installer.sh" -o "$TMP"
pct push "$CTID" "$TMP" /root/installer.sh
pct exec "$CTID" -- bash /root/installer.sh "$DEPOT" "$BRANCHE"
echo
echo "Pour mettre à jour plus tard : pct exec $CTID -- bash /root/installer.sh $DEPOT $BRANCHE"
