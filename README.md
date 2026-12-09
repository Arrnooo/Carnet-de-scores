# Carnet de scores

Compteur de points pour jeux de société, sans publicité ni compte en ligne.
Deux versions du même carnet, au choix selon la façon dont tu veux sauvegarder tes données :

- **Application web** (GitHub Pages) : installable, 100 % hors ligne, données sur l'appareil,
  sauvegarde par téléchargement d'un fichier.
- **APK Android** : synchronisée entre plusieurs téléphones grâce à un petit serveur hébergé
  chez soi (Proxmox, Debian ou Docker).

<p>
  <img src="docs/captures/accueil.png" width="260" alt="Écran d'accueil">
  <img src="docs/captures/partie.png" width="260" alt="Partie en cours">
  <img src="docs/captures/stats.png" width="260" alt="Statistiques">
</p>

*Captures réalisées avec des données fictives.*

## Fonctionnalités

- **10 jeux dans la bibliothèque** (dossier [`jeux/`](jeux/)) : 6 qui prend, Les Cinq Rois, Flip 7, Kingdomino, Papayoo, Qwixx, Skyjo, Trio, Uno, Wizard
- **Calculs assistés** : dernier score complété quand le total d'une manche est fixe, annonces et plis, domaines et couronnes, score doublé
- **Bibliothèque de jeux en ligne** : ajout en un appui depuis l'application (*Ajouter un jeu → Bibliothèque en ligne*)
- **Ajout de jeux** simples ou par import JSON depuis l'application
- **Joueurs, historique et statistiques** : taux de victoire, séries, records, duels
- **Hors ligne** : jouer ne demande jamais de réseau
- **APK** : synchronisation automatique dès que le serveur est joignable
- **Version web** : aucune donnée envoyée, sauvegarde par fichier téléchargé
- **Choix proposé** quand deux téléphones ont saisi différemment la même manche

## Quelle version choisir ?

| | **Application web** | **APK Android** |
|---|---|---|
| Pour qui | toute personne, Android ou iPhone | Android, plusieurs joueurs qui partagent leurs parties |
| Données | sur l'appareil seulement | sur chaque téléphone et sur ton serveur |
| Sauvegarde | fichier téléchargé (à ranger sur Drive, OneDrive, par e-mail…) ou texte copié | le serveur garde une copie ; restauration depuis un texte possible |
| Synchronisation | non | oui, automatique |
| Mise en place | ouvrir une adresse web | installer un serveur, puis l'APK |
| Bibliothèque de jeux | oui | oui |

### Version web

Adresse : **https://arrnooo.github.io/Carnet-de-scores/**

Ouvre-la dans le navigateur, puis « Installer » ou « Ajouter à l'écran d'accueil ».

Après la première ouverture avec Internet, l'application démarre sans réseau. Les données restent
dans le navigateur : sans sauvegarde, elles disparaissent si on vide les données du site (ou, sur
iPhone, si le site n'est pas ouvert pendant longtemps). L'application rappelle de sauvegarder
après 30 jours.

Les sections 1 à 3 ci-dessous ne concernent que l'**APK avec synchronisation**.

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

Choisis **une seule** des trois méthodes. Dans les commandes, remplace `UTILISATEUR/DEPOT`
par l'adresse de ce dépôt.

### Proxmox (automatique)

Dans le *Shell* du nœud Proxmox :

```bash
curl -fsSL https://raw.githubusercontent.com/UTILISATEUR/DEPOT/main/proxmox.sh -o proxmox.sh
bash proxmox.sh UTILISATEUR/DEPOT
```

Le script crée un conteneur Debian non privilégié (1 cœur, 256 Mo, 4 Go), puis installe le
serveur. Il demande notamment une **adresse IP libre**, à choisir hors de la plage DHCP de
ta box, au format `192.168.1.50/24`. Le dépôt doit être public.

### Debian ou Ubuntu avec systemd

En root :

```bash
apt update && apt install -y git
git clone https://github.com/UTILISATEUR/DEPOT.git carnet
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

Télécharge `CarnetDeScores.apk` depuis la page **Releases** du dépôt (version « APK Android »),
puis passe à [l'installation sur le téléphone](#installation-sur-le-téléphone). Les sections
suivantes ne servent qu'à le compiler toi-même. Un APK que tu compiles avec une autre clé porte
une autre signature : il ne s'installe pas par-dessus celui des Releases.

### Compilation automatique par GitHub (pour le propriétaire du dépôt)

> Astuce : le dossier caché `.github` n'est souvent pas envoyé par glisser-déposer sur le site GitHub. S'il manque, *Add file → Create new file* avec le nom `.github/workflows/apk.yml`.

Le fichier `.github/workflows/apk.yml` compile et signe l'APK, puis la publie dans les Releases, à
chaque modification de l'application et sur demande (onglet *Actions → Compiler l'APK Android →
Run workflow*). Il lui faut une clé de signature, fournie par deux **secrets** du dépôt
(*Settings → Secrets and variables → Actions → New repository secret*) :

| Secret | Contenu |
|---|---|
| `CLE_JKS_B64` | le fichier `cle.jks` encodé en texte : `base64 -w0 cle.jks` (Linux), `base64 -i cle.jks` (Mac) |
| `MDP_CLE` | le mot de passe de la clé |

Le journal de compilation affiche l'**empreinte SHA-256** de la clé : elle doit être identique d'une compilation à l'autre. Si elle change, les APK ne se mettront plus à jour par-dessus. GitHub ne permet jamais de relire un secret : **garde une copie de `cle.jks` et de son mot de
passe** ailleurs, sans les publier dans le dépôt. Pour mettre à jour une appli déjà installée, la
clé doit rester la même et le code de version (`--version-code` dans `compiler.sh`, `versionCode`
dans `android/app/build.gradle`) doit augmenter.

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
2. Au premier lancement, la barre du haut indique « Synchro à configurer » : ouvre l'onglet **Réglages**.
3. Saisis l'adresse `http://IP-DU-SERVEUR:8765` et le jeton, puis **Enregistrer**.
4. L'indicateur en haut de l'écran doit afficher **À jour**.

Fais-le avant de créer des joueurs. Avec WireGuard, l'IP du serveur doit faire partie des
adresses autorisées (`AllowedIPs`).

### Retrouver le jeton

Le jeton est écrit dans le fichier `/etc/carnet.env` du serveur, sur la ligne `JETON=`.

| Installation | Commande |
|---|---|
| Proxmox (à lancer dans le shell de l'hôte Proxmox, `NUMERO` = numéro du conteneur) | `pct exec NUMERO -- grep '^JETON=' /etc/carnet.env` |
| Debian ou Ubuntu (en root, sur le serveur) | `grep '^JETON=' /etc/carnet.env` |
| Docker | valeur de `JETON` dans `serveur/docker-compose.yml` |

La commande affiche `JETON=` suivi du jeton : saisis seulement ce qui suit le signe `=`, sans espace.
Si tu ne connais plus le numéro du conteneur Proxmox : `pct list`.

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

**Import JSON** : *Ajouter un jeu → Importer un jeu*. Colle le JSON ou choisis un fichier ;
l'application le vérifie, signale les erreurs, puis l'enregistre et le synchronise.
Le format est décrit dans [jeux/FORMAT.md](jeux/FORMAT.md), avec une consigne pour
faire écrire le JSON par un assistant IA. Trois types couvrent les jeux fournis : `manches`,
`pari` et `fiche`. Une mécanique qui n'entre dans aucun de ces types demande de modifier l'application.

**Bibliothèque en ligne** : *Ajouter un jeu → Bibliothèque en ligne → Charger*, puis **Ajouter**.
L'application lit `jeux/index.json` sur GitHub (adresse modifiable, https obligatoire) ; aucune
connexion n'a lieu tant que tu ne touches pas *Charger*. Chaque fichier est vérifié comme un
import JSON avant d'être enregistré. Pour proposer un jeu, voir [jeux/README.md](jeux/README.md).

**Jeu fourni d'office** : ajoute-le à `serveur/jeux.json`, puis relance l'installation (ou
redémarre le conteneur Docker). Les nouveaux identifiants sont ajoutés ; les jeux déjà connus
du serveur ne sont pas modifiés.

## Mettre à jour

| Quoi | Comment |
|---|---|
| Serveur Proxmox | `pct exec NUMERO -- bash /root/installer.sh UTILISATEUR/DEPOT` |
| Serveur Debian | `git -C carnet pull && bash carnet/installer.sh` |
| Serveur Docker | remplace les fichiers (garde ton jeton et `donnees/`), puis `docker compose restart` |
| Version web | publie les changements sur GitHub ; change `VERSION` dans `docs/sw.js` pour que les appareils récupèrent la nouvelle version |
| APK | augmente le **code de version** (`--version-code` dans `compiler.sh`, `versionCode` dans `android/app/build.gradle`) : Android refuse une mise à jour dont le code n'est pas supérieur. Recompile avec **la même clé**, installe par-dessus |

Une mise à jour par les scripts conserve le jeton et les données.

## Sauvegarder

- Proxmox : planifie une sauvegarde du conteneur.
- Debian : sauvegarde `/var/lib/carnet/`, service arrêté (`systemctl stop carnet`).
- Docker : sauvegarde `serveur/donnees/`, conteneur arrêté.
- Le serveur est la copie de secours de l'APK : sauvegarde-le (voir ci-dessus).
- Le serveur garde aussi **une copie de la base par jour** (14 conservées) dans le dossier `sauvegardes/` à côté de la base (`/var/lib/carnet/sauvegardes/`). Cela protège d'une erreur, pas d'une panne du disque : garde quand même une sauvegarde du conteneur ailleurs. Pour restaurer, arrête le service, remplace `carnet.db` par une de ces copies et relance.
- Cette fonction demande de **mettre à jour le conteneur** (commande de la section *Mettre à jour*) ; l'APK, elle, n'a pas à être réinstallée.
- Version web : *Réglages → Télécharger un fichier*, à refaire de temps en temps, puis dépose le fichier dans ton cloud (Drive, OneDrive…) depuis le gestionnaire de fichiers du téléphone.
- En cas de perte : *Réglages → Restauration* (APK et web) ajoute les données d'une sauvegarde sans modifier l'existant.

## Dépannage

| Problème | À vérifier |
|---|---|
| Le service ne démarre pas | `journalctl -u carnet -n 30` ou `docker compose logs` |
| Jeton refusé | recopie-le sans espace |
| Serveur injoignable | IP, port 8765, pare-feu, VPN |
| Fonctionne à la maison seulement | configuration du VPN ; le réseau visité utilise peut-être la même plage d'adresses |

## Organisation du dépôt

```
docs/                      l'application web (index.html, manifest, service worker, icônes) et les captures
jeux/                      bibliothèque de jeux (un fichier JSON par jeu) et FORMAT.md
outils/jeux.py             vérifie les jeux et génère jeux/index.json
.github/workflows/         vérification automatique de la bibliothèque
serveur/                   serveur, liste des jeux, configuration Docker
android/                   enveloppe Android (reprend docs/ comme contenu)
proxmox.sh                 création du conteneur Proxmox
installer.sh               installation et mise à jour du serveur
compiler.sh                fabrication de l'APK sans Android Studio
```

La liste initiale des jeux est aussi intégrée à `docs/index.html` (`JEUX_INITIAUX`) pour le
premier lancement hors ligne.

## État du projet

Projet personnel. Les deux versions ont été testées avec des navigateurs simulés (hors ligne,
réglages, bibliothèque, sauvegarde, synchronisation entre deux appareils). **Pas encore validé** sur
de vrais appareils : l'APK en synchronisation avec le serveur, le chargement de la bibliothèque dans
l'APK, l'installation depuis GitHub Pages, ainsi que la
création du conteneur Proxmox, Docker et la compilation avec Android Studio. Les retours sont bienvenus.

Les noms de jeux appartiennent à leurs propriétaires respectifs. Ce projet n'est affilié à
aucun éditeur. Vérifie les règles de score avec celles de ton édition.
