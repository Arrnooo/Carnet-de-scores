#!/bin/sh
# Compilation sans Android Studio (voir les deux environnements ci-dessous) + JDK
set -e
cd "$(dirname "$0")"
M=android/app/src/main
# Deux environnements possibles :
#  - SDK Android (GitHub Actions, Android Studio installé) : ANDROID_HOME défini, outils « build-tools » et d8
#  - paquets Debian/Ubuntu (aapt apksigner zipalign dalvik-exchange android-sdk-platform-23)
SDK=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
if [ -n "$SDK" ] && [ -d "$SDK/build-tools" ]; then
  if [ -n "${BUILD_TOOLS:-}" ]; then BT="$SDK/build-tools/$BUILD_TOOLS"; else BT=$(ls -d "$SDK"/build-tools/*/ | sort -V | tail -1); fi
  J=$(ls -d "$SDK"/platforms/android-*/ | sort -V | tail -1)android.jar
  PATH="$BT:$PATH"; MODE=sdk
else
  J=/usr/lib/android-sdk/platforms/android-23/android.jar; MODE=debian
fi
T=$(mktemp -d); mkdir "$T/classes" "$T/assets"
# les fichiers de l'application web (docs/) deviennent le contenu de l'APK, sans captures ni service worker
cp -r docs/index.html docs/icons "$T/assets/"
sed 's/<manifest xmlns:android="[^"]*"/& package="fr.maison.carnet"/' $M/AndroidManifest.xml > "$T/AndroidManifest.xml"
javac -nowarn --release 8 -classpath "$J" -d "$T/classes" $M/java/fr/maison/carnet/MainActivity.java
if [ "$MODE" = sdk ]; then
  d8 --lib "$J" --min-api 26 --output "$T" $(find "$T/classes" -name '*.class')
else
  dalvik-exchange --dex --min-sdk-version=26 --output="$T/classes.dex" "$T/classes"
fi
aapt package -f -M "$T/AndroidManifest.xml" -S $M/res -I "$J" -A "$T/assets" --min-sdk-version 26 --target-sdk-version 34 --version-code 8 --version-name 1.0 -F "$T/brut.apk"
(cd "$T" && aapt add brut.apk classes.dex >/dev/null)
zipalign -f 4 "$T/brut.apk" "$T/aligne.apk"
CLE=${CLE:-cle.jks}
if [ -z "${MDP_CLE:-}" ]; then
  if [ -t 0 ]; then
    printf 'Mot de passe de la clé de signature (6 caractères minimum) : '
    stty -echo; read -r MDP_CLE; stty echo; echo
  else
    echo "ERREUR : MDP_CLE est vide. Sur GitHub, crée le secret MDP_CLE (Settings > Secrets and variables > Actions > Repository secrets)." >&2; exit 1
  fi
fi
export MDP_CLE
if [ -n "${CI:-}" ] && [ ! -s "$CLE" ]; then
  echo "ERREUR : la clé de signature est absente ou vide. Sur GitHub, vérifie le secret CLE_JKS_B64." >&2; exit 1
fi
[ -f "$CLE" ] || keytool -genkeypair -keystore "$CLE" -storepass:env MDP_CLE -keypass:env MDP_CLE -alias carnet -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=Carnet de scores"
apksigner sign --ks "$CLE" --ks-key-alias carnet --ks-pass env:MDP_CLE --out CarnetDeScores.apk "$T/aligne.apk"
apksigner verify --verbose CarnetDeScores.apk | head -6
echo "Empreinte de la clé (identique d'une version à l'autre = mise à jour possible) :"
apksigner verify --print-certs CarnetDeScores.apk | grep "SHA-256"
aapt dump badging CarnetDeScores.apk | head -8
rm -rf "$T" CarnetDeScores.apk.idsig
