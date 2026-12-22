#!/usr/bin/env bash
# Тестовый APK: оригинал из релиза apk + наши патчи SWF без браузерных заглушек.
# Ставится рядом с оригиналом (другое имя пакета). Результат: релиз build.
set -eu
T=/tmp/apkbuild
mkdir -p "$T" out/apk

# 1) Игровой SWF для приложения: те же патчи, но без stubs_more
cp out/patched.swf "$T/web.swf"
trap 'cp "$T/web.swf" out/patched.swf' EXIT
cp raw_assets/bmmClientCC.swf out/patched.swf
# В AIR свойство cacheAsBitmapMatrix есть, браузерную замену строки не делаем
sed 's/abc, c = air_props_fix(abc)$/abc, c = abc, 0/' scripts/patch_code.py > "$T/patch_code_apk.py"
grep -q 'abc, c = abc, 0' "$T/patch_code_apk.py"
for s in "$T/patch_code_apk.py" scripts/patch_unlock.py scripts/patch_trace.py tools/local_campaign.py \
         scripts/fix_boss.py scripts/fix_upgrade.py scripts/fix_offers.py scripts/fix_menu.py \
         scripts/fix_tutorial.py scripts/fix_features.py; do
  echo "== $s"
  python3 "$s"
done
cp out/patched.swf "$T/game.swf"

# 2) Разбор оригинала
gh release download apk -D "$T" -p '*.apk' --clobber
ORIG=$(ls "$T"/air.*.apk | head -1)
gh release download -R iBotPeaches/Apktool -p 'apktool_*.jar' -O "$T/apktool.jar" --clobber
java -jar "$T/apktool.jar" d -s -f -o "$T/src" "$ORIG"
cp "$T/game.swf" "$T/src/assets/bmmClientCC.swf"

# 3) Другое имя пакета и название
python3 - "$T/src" <<'EOF'
import glob, re, sys
src = sys.argv[1]
OLD, NEW = "air.com.supermechs.superapp", "air.com.supermechs.offline"
p = src + "/AndroidManifest.xml"
m = open(p, encoding="utf-8").read()
m = m.replace('package="%s"' % OLD, 'package="%s"' % NEW)
m = re.sub(r'android:name="\.', 'android:name="%s.' % OLD, m)
m = m.replace('android:authorities="%s' % OLD, 'android:authorities="%s' % NEW)
m = re.sub(r'"%s\.((permission\.)?(C2D_MESSAGE|DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION))"' % re.escape(OLD),
           r'"%s.\1"' % NEW, m)
open(p, "w", encoding="utf-8").write(m)
for f in glob.glob(src + "/res/values*/strings.xml"):
    s = open(f, encoding="utf-8").read()
    open(f, "w", encoding="utf-8").write(s.replace(">Super Mechs<", ">Mechs Offline<"))
print("пакет:", NEW)
EOF

# 4) Сборка и подпись. Ключ один и тот же, чтобы новые версии ставились поверх
java -jar "$T/apktool.jar" b "$T/src" -o "$T/unsigned.apk"
BT=$(ls -d "${ANDROID_HOME:-/usr/local/lib/android/sdk}"/build-tools/* | sort -V | tail -1)
"$BT/zipalign" -p -f 4 "$T/unsigned.apk" "$T/aligned.apk"
if [ ! -f out/apk/test.keystore ]; then
  keytool -genkeypair -keystore out/apk/test.keystore -storepass mechtest -keypass mechtest \
    -alias mech -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Mech Project"
fi
"$BT/apksigner" sign --ks out/apk/test.keystore --ks-pass pass:mechtest --out "$T/mechs-offline.apk" "$T/aligned.apk"
"$BT/apksigner" verify "$T/mechs-offline.apk" > /dev/null
"$BT/aapt" dump badging "$T/mechs-offline.apk" | grep -E "^package|launchable|native-code"
ls -l "$T/mechs-offline.apk"

# 5) Выкладываем
gh release view build > /dev/null 2>&1 || gh release create build --title "Тестовый APK" --notes "Сборка из main" --latest=false
gh release upload build "$T/mechs-offline.apk" --clobber
echo "APK ГОТОВ"
