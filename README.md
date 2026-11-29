# Carnet de scores

Compteur de points pour jeux de société, sans publicité ni compte en ligne.
Une application Android qui fonctionne hors ligne et se synchronise entre plusieurs
téléphones grâce à un petit serveur hébergé chez soi.

<p>
  <img src="docs/accueil.png" width="260" alt="Écran d'accueil">
  <img src="docs/partie.png" width="260" alt="Partie en cours">
  <img src="docs/stats.png" width="260" alt="Statistiques">
</p>

*Captures réalisées avec des données fictives.*

## Fonctionnalités

- **9 jeux fournis** : 6 qui prend, Les Cinq Rois, Flip 7, Kingdomino, Papayoo, Qwixx, Skyjo, Uno, Wizard
- **Calculs assistés** : dernier score complété quand le total d'une manche est fixe, annonces et plis, domaines et couronnes, score doublé
- **Ajout de jeux** simples depuis l'application
- **Joueurs, historique et statistiques** : taux de victoire, séries, records, duels
- **Hors ligne**, avec synchronisation automatique dès que le serveur est joignable
- **Choix proposé** quand deux téléphones ont saisi différemment la même manche

## Comment ça marche

```
Téléphone 1 ─┐
             ├── réseau local ou VPN ── serveur (Python + SQLite)
Téléphone 2 ─┘
```

## Ce qu'il faut

| Élément | Besoin |
|---|---|
| Téléphones | Android 8 ou plus récent (pas de version iPhone) |
| Serveur | Proxmox, une machine Debian/Ubuntu, ou Docker |
| Accès hors de chez soi | un VPN vers la maison, par exemple WireGuard |

L'installation se fait en trois étapes : [le serveur](#1-installer-le-serveur),
[l'application](#2-fabriquer-lapplication), puis [la connexion](#3-connecter-les-téléphones).

> **Sécurité.** Le serveur communique en HTTP non chiffré. Utilise-le uniquement sur ton
> réseau local ou à travers un VPN. **N'ouvre jamais son port (8765) sur Internet.**

## 1. Installer le serveur

Choisis **une seule** des trois méthodes. Dans les commandes, remplace `Arrnooo/Carnet-de-scores`
par l'adresse de ce dépôt.

### Proxmox (automatique)

Dans le *Shell* du nœud Proxmox :

```bash
curl -fsSL https://raw.githubusercontent.com/Arrnooo/Carnet-de-scores/main/proxmox.sh -o proxmox.sh
bash proxmox.sh Arrnooo/Carnet-de-scores
```

Le script crée un conteneur Debian non privilégié (1 cœur, 256 Mo, 4 Go), puis installe le
serveur. Il demande notamment une **adresse IP libre**, à choisir hors de la plage DHCP de
ta box, au format `192.168.1.50/24`. Le dépôt doit être public.

### Debian ou Ubuntu avec systemd

En root :

```bash
apt update && apt install -y git
git clone https://github.com/Arrnooo/Carnet-de-scores.git carnet
bash carnet/installer.sh
```

### Docker

1. Copie le dossier `serveur` sur la machine.
2. Dans `docker-compose.yml`, remplace la valeur de `JETON` par une longue phrase secrète
   (12 caractères minimum).
3. Dans ce dossier : `docker compose up -d`

La base est créée dans `serveur/donnees/`.

### Le jeton

Le **jeton** est le mot de passe commun au serveur et aux téléphones. Les deux scripts le
génèrent et l'affichent à la fin. Pour le relire sur le serveur : `cat /etc/carnet.env`.

## 2. Fabriquer l'application

### APK prêt à installer

Télécharge `CarnetDeScores-1.2.apk` depuis la page **Releases** du dépôt, puis passe à
[l'installation sur le téléphone](#installation-sur-le-téléphone). Les sections suivantes ne
servent qu'à le compiler toi-même. Un APK que tu compiles porte une autre signature : il ne
s'installe pas par-dessus celui des Releases.

### Avec Debian ou Ubuntu

```bash
sudo apt update
sudo apt install -y aapt apksigner zipalign dalvik-exchange android-sdk-platform-23 default-jdk-headless
sh compiler.sh
```

Le script demande un mot de passe, crée ta clé de signature `cle.jks` au premier lancement
et produit `CarnetDeScores.apk`. La disponibilité de ces paquets dépend de la version de la
distribution.

### Avec Android Studio

Ouvre le dossier `android`, accepte le téléchargement des composants proposés, puis lance
*Build > Build APK(s)*. Le fichier se trouve dans `android/app/build/outputs/apk/debug/`.
Cette méthode n'a pas encore été testée.

### Installation sur le téléphone

Copie l'APK sur chaque téléphone, ouvre-le et autorise temporairement l'installation depuis
cette source. Installe le même fichier partout.

**Conserve ta clé de signature et son mot de passe**, sans les publier. Sans eux, une mise à
jour oblige à désinstaller l'application, ce qui efface les données non synchronisées.

## 3. Connecter les téléphones

1. Connecte le téléphone au réseau de la maison (ou active le VPN).
2. Dans l'application, ouvre l'onglet **Synchro**.
3. Saisis l'adresse `http://IP-DU-SERVEUR:8765` et le jeton, puis **Enregistrer**.
4. L'indicateur en haut de l'écran doit afficher **À jour**.

Fais-le avant de créer des joueurs. Avec WireGuard, l'IP du serveur doit faire partie des
adresses autorisées (`AllowedIPs`).

## Utilisation

Ajoute les joueurs, choisis un jeu, puis valide chaque manche.

| Indicateur | Signification |
|---|---|
| À jour | ce téléphone vient d'échanger avec le serveur |
| En attente | des saisies restent à envoyer |
| Hors ligne | serveur injoignable, tu peux continuer à jouer |
| Choix à faire | deux versions d'une partie diffèrent |

La synchronisation a lieu quand l'application est à l'écran : à l'ouverture, après chaque
saisie, puis toutes les 5 secondes environ. « À jour » ne garantit pas que les autres
téléphones ont tout envoyé.

En cas de modifications concurrentes :

- **même manche saisie différemment** ou fin de partie incertaine : l'application demande quelle version garder ;
- **même joueur ou même jeu** : la version du serveur est conservée ;
- **partie supprimée d'un côté, modifiée de l'autre** : la partie modifiée est conservée ;
- **deux joueurs au prénom identique** : ils sont considérés comme la même personne.

## Ajouter un jeu

**Jeu simple** : bouton *Ajouter un jeu* (nombre de joueurs, sens du score, condition de fin,
total fixe par manche, scores négatifs).

**Jeu à mécanique particulière** : ajoute une entrée dans `serveur/jeux.json`, puis relance
l'installation (ou redémarre le conteneur Docker). Les nouveaux identifiants sont ajoutés ;
les jeux déjà connus du serveur ne sont pas modifiés.

| `type` | Usage | Champs principaux | Exemple |
|---|---|---|---|
| `manches` | points saisis à chaque manche | `fin` (`score` ou `manches`), `totalManche`, `negatif`, `double` | `papayoo` |
| `pari` | annonces et plis | `manchesParJoueurs`, `bonus`, `parPli`, `malus` | `wizard` |
| `fiche` | décompte unique | `champs` de type `produits`, `bonus`, `triangle` ou `nombre` | `kingdomino` |

Champs communs : `nom`, `type`, `min`, `max` (joueurs), `sens` (`haut` ou `bas`) et `aide`.
Une mécanique qui n'entre dans aucun de ces types demande de modifier l'application.

## Mettre à jour

| Quoi | Comment |
|---|---|
| Serveur Proxmox | `pct exec NUMERO -- bash /root/installer.sh Arrnooo/Carnet-de-scores` |
| Serveur Debian | `git -C carnet pull && bash carnet/installer.sh` |
| Serveur Docker | remplace les fichiers (garde ton jeton et `donnees/`), puis `docker compose restart` |
| Application | augmente le numéro de version dans `compiler.sh` et `android/app/build.gradle`, recompile avec **la même clé**, installe par-dessus |

Une mise à jour par les scripts conserve le jeton et les données.

## Sauvegarder

- Proxmox : planifie une sauvegarde du conteneur.
- Debian : sauvegarde `/var/lib/carnet/`, service arrêté (`systemctl stop carnet`).
- Docker : sauvegarde `serveur/donnees/`, conteneur arrêté.

## Dépannage

| Problème | À vérifier |
|---|---|
| Le service ne démarre pas | `journalctl -u carnet -n 30` ou `docker compose logs` |
| Jeton refusé | recopie-le sans espace |
| Serveur injoignable | IP, port 8765, pare-feu, VPN |
| Fonctionne à la maison seulement | configuration du VPN ; le réseau visité utilise peut-être la même plage d'adresses |

## Organisation du dépôt

```
proxmox.sh                 création du conteneur Proxmox
installer.sh               installation et mise à jour du serveur
compiler.sh                fabrication de l'APK sans Android Studio
serveur/                   serveur, liste des jeux, configuration Docker
android/                   application (interface : app/src/main/assets/index.html)
docs/                      captures d'écran
```

La liste initiale des jeux est aussi intégrée à `index.html` (`JEUX_INITIAUX`) pour le
premier lancement hors ligne.

## État du projet

Projet personnel. La synchronisation a été testée avec des appareils simulés dans un
navigateur. L'APK sur différents téléphones, la création du conteneur Proxmox, Docker et la
compilation avec Android Studio restent à valider. Les retours sont bienvenus.

Les noms de jeux appartiennent à leurs propriétaires respectifs. Ce projet n'est affilié à
aucun éditeur. Vérifie les règles de score avec celles de ton édition.
