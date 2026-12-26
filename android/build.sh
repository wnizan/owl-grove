#!/usr/bin/env bash
# Build the DEV downloads into dist/:
#   owl-dev.apk   installable Android app (sits next to the live game, with its own save)
#   owl-dev.html  the same build as a single file, for opening on a computer
#
# Needs: JDK 17+, python3 with Pillow, and on Ubuntu:
#   apt-get install aapt apksigner zipalign dalvik-exchange android-sdk-platform-23
# KEYSTORE must point at the same file for every build, or a new APK will not install over the old one.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
dist="$root/dist"
mkdir -p "$dist"

jar="${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}"
keystore="${KEYSTORE:-$here/dev.keystore}"
app_ver="$(sed -n "s/^const APP_VER='\(.*\)';.*/\1/p" "$root/index.html")"
build="$(git -C "$root" rev-list --count HEAD)"

if [ ! -f "$keystore" ]; then
  echo "No keystore at $keystore, creating a new DEV key."
  keytool -genkeypair -keystore "$keystore" -storepass android -keypass android \
    -alias dev -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Owl DEV"
fi

python3 "$here/prepare.py" "$work/stage" "DEV $app_ver · $build"
cp -r "$here/res/." "$work/stage/res/"

mkdir -p "$work/classes"
javac -nowarn -source 8 -target 8 -classpath "$jar" -d "$work/classes" $(find "$here/src" -name '*.java')
dalvik-exchange --dex --min-sdk-version=26 --output="$work/classes.dex" "$work/classes"

aapt package -f -M "$here/AndroidManifest.xml" -S "$work/stage/res" -A "$work/stage/assets" -I "$jar" \
  --min-sdk-version 26 --target-sdk-version 34 \
  --version-code "$build" --version-name "$app_ver-dev.$build" --replace-version \
  -F "$work/unaligned.apk"
(cd "$work" && aapt add unaligned.apk classes.dex >/dev/null)
zipalign -f -p 4 "$work/unaligned.apk" "$work/aligned.apk"
apksigner sign --ks "$keystore" --ks-pass pass:android --key-pass pass:android \
  --out "$dist/owl-dev.apk" "$work/aligned.apk"
rm -f "$dist/owl-dev.apk.idsig"
apksigner verify "$dist/owl-dev.apk"
rm -rf "$dist/owl-dev"
cp -r "$work/stage/assets" "$dist/owl-dev"

echo "Built $app_ver-dev.$build:"
ls -l "$dist"
