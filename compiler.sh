#!/bin/sh
# Compilation sans Android Studio (Debian/Ubuntu : aapt apksigner zipalign dalvik-exchange android-sdk-platform-23 + JDK)
set -e
cd "$(dirname "$0")"
M=android/app/src/main; J=/usr/lib/android-sdk/platforms/android-23/android.jar
T=$(mktemp -d); mkdir "$T/classes" "$T/assets"
# les fichiers de l'application web (docs/) deviennent le contenu de l'APK, sans captures ni service worker
cp -r docs/index.html docs/icons "$T/assets/"
sed 's/<manifest xmlns:android="[^"]*"/& package="fr.maison.carnet"/' $M/AndroidManifest.xml > "$T/AndroidManifest.xml"
javac -nowarn --release 8 -classpath $J -d "$T/classes" $M/java/fr/maison/carnet/MainActivity.java
dalvik-exchange --dex --min-sdk-version=26 --output="$T/classes.dex" "$T/classes"
aapt package -f -M "$T/AndroidManifest.xml" -S $M/res -I $J -A "$T/assets" --min-sdk-version 26 --target-sdk-version 34 --version-code 8 --version-name 1.0 -F "$T/brut.apk"
(cd "$T" && aapt add brut.apk classes.dex >/dev/null)
zipalign -f 4 "$T/brut.apk" "$T/aligne.apk"
CLE=${CLE:-cle.jks}
if [ -z "${MDP_CLE:-}" ]; then
  printf 'Mot de passe de la clé de signature (6 caractères minimum) : '
  stty -echo; read -r MDP_CLE; stty echo; echo
fi
export MDP_CLE
[ -f "$CLE" ] || keytool -genkeypair -keystore "$CLE" -storepass:env MDP_CLE -keypass:env MDP_CLE -alias carnet -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=Carnet de scores"
apksigner sign --ks "$CLE" --ks-key-alias carnet --ks-pass env:MDP_CLE --out CarnetDeScores.apk "$T/aligne.apk"
apksigner verify --verbose CarnetDeScores.apk | head -6
aapt dump badging CarnetDeScores.apk | head -8
rm -rf "$T" CarnetDeScores.apk.idsig
