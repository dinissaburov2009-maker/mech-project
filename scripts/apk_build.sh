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
for s in scripts/patch_code.py scripts/patch_unlock.py scripts/patch_trace.py tools/local_campaign.py \
         scripts/fix_boss.py scripts/fix_upgrade.py scripts/fix_offers.py scripts/fix_menu.py \
         scripts/fix_tutorial.py scripts/fix_features.py; do
  echo "== $s"
  python3 "$s"
done

# В AIR свойство cacheAsBitmapMatrix есть: возвращаем строку, заменённую для браузера.
# Делаем это после всех патчей, потому что local_campaign сверяет отпечаток клиента.
python3 - <<'EOF'
import struct, zlib
src = open("tools/build_patched.py", encoding="utf-8").read()
exec(src.split("usage_report()\nmake_interfaces()\ncompile_stubs()\ninject()")[0])
OLD, NEW = b"cacheAsBitmapMatrix", b"cacheAsBitmap"

def pool(abc):
    p = 4
    for _ in range(2):
        n, p = u30(abc, p)
        for _ in range(max(n - 1, 0)):
            _, p = u30(abc, p)
    n, p = u30(abc, p)
    p += 8 * max(n - 1, 0)
    n, p = u30(abc, p)
    out = [None]
    for _ in range(max(n - 1, 0)):
        start = p
        size, p = u30(abc, p)
        out.append((start, p + size, abc[p:p + size]))
        p += size
    return out

def abcs(path):
    version, head, tags = read_swf(path)
    return version, head, tags

_, _, orig = abcs("raw_assets/bmmClientCC.swf")
version, head, tags = abcs("out/patched.swf")
orig = [d for c, _, d in orig if c == 82]
parts, k, count = [head], 0, 0
for code, whole, data in tags:
    if code == 82:
        old = orig[k]
        k += 1
        a = pool(old[old.index(b"\0", 4) + 1:])
        start = data.index(b"\0", 4) + 1
        abc = data[start:]
        b = pool(abc)
        ids = [i for i in range(1, len(a)) if a[i][2] == OLD]
        for i in reversed(ids):
            s, e, value = b[i]
            assert value == NEW, value
            abc = abc[:s] + bytes([len(OLD)]) + OLD + abc[e:]
        if ids:
            data = data[:start] + abc
            whole = struct.pack("<HI", (82 << 6) | 63, len(data)) + data
            count += len(ids)
    parts.append(whole)
body = b"".join(parts)
with open("out/patched.swf", "wb") as f:
    f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
print("возвращено cacheAsBitmapMatrix:", count)
EOF

# Normalize native repeat defaults before AIR integer conversion.
python3 scripts/fix_greensock_repeat.py out/patched.swf

# Админка только для APK. Идёт последней: добавляет в SWF свой блок кода.
echo "== tests/test_catalog.py"
python3 tests/test_catalog.py
echo "== scripts/fix_admin_ui.py"
python3 scripts/fix_admin_ui.py
python3 scripts/fix_xp_ui.py out/patched.swf
python3 tests/test_xp_ui.py out/patched.swf
cp out/patched.swf "$T/factory-idle-before.swf"
python3 scripts/fix_factory_idle.py out/patched.swf
python3 tests/test_factory_idle.py "$T/factory-idle-before.swf" out/patched.swf
cp out/patched.swf "$T/factory-batch20-before.swf"
python3 scripts/fix_factory_cards20.py out/patched.swf
python3 tests/test_factory_batch20.py "$T/factory-batch20-before.swf" out/patched.swf
echo "== tests/test_graphics.py"
python3 tests/test_graphics.py out/patched.swf
echo "== tests/test_upgrade.py"
python3 tests/test_upgrade.py out/patched.swf
echo "== tests/test_air_cache.py"
python3 tests/test_air_cache.py
echo "== tests/test_base_rewards.py"
python3 tests/test_base_rewards.py
echo "== tests/test_campaign_table.py"
python3 tests/test_campaign_table.py out/patched.swf
python3 tests/test_campaign_scaling.py out/patched.swf
python3 tests/test_campaign_vehicles.py out/patched.swf
echo "== tests/test_weight_overload.py"
python3 tests/test_weight_overload.py out/patched.swf
python3 tests/test_guest_mech_capacity.py out/patched.swf
python3 tests/test_tutorial_factory_persistence.py out/patched.swf
python3 tests/test_tutorial_starter_tokens.py out/patched.swf
python3 tests/test_low_level_champion.py out/patched.swf
python3 tests/test_arena_5000_catalog.py
echo "== tests/test_boss_catalog.py"
python3 tests/test_boss_catalog.py out/patched.swf
echo "== tests/test_quest_claims.py"
python3 tests/test_quest_claims.py out/patched.swf
echo "== tests/test_direct_equip.py"
python3 tests/test_direct_equip.py out/patched.swf
echo "== tests/test_opponent_generator.py"
python3 tests/test_opponent_generator.py out/patched.swf
echo "== tests/test_vs_watchdog.py"
python3 tests/test_vs_watchdog.py out/patched.swf
python3 tests/test_arena_local.py out/patched.swf
python3 tests/test_arena_replay.py out/patched.swf
python3 tests/test_arena_combat.py out/patched.swf
python3 tests/test_arena_team.py out/patched.swf
python3 tests/test_arena_ui.py out/patched.swf
python3 tests/test_arena_bots.py out/patched.swf
python3 tests/test_daily_login.py
python3 tests/test_arena_economy.py out/patched.swf
python3 tests/test_arena_perks.py out/patched.swf
python3 tests/test_arena_daily_ui.py out/patched.swf
python3 tests/test_arena_emotes.py out/patched.swf
python3 tests/test_arena_turn_clock.py out/patched.swf
python3 tests/test_arena_season.py out/patched.swf
python3 tests/test_arena_rank_admin.py out/patched.swf
python3 tests/test_arena_rewards.py out/patched.swf
python3 tests/test_local_league.py
python3 tests/test_raid_practice.py out/patched.swf
python3 tests/test_difficulty_touch.py out/patched.swf
python3 tests/test_gold_shop.py out/patched.swf
python3 tests/test_premium_shop.py out/patched.swf
python3 tests/test_mech_shop_observed.py out/patched.swf
python3 tests/test_token_reference_shop.py out/patched.swf
python3 tests/test_local_clan.py out/patched.swf
python3 tests/test_campaign_resume.py out/patched.swf
python3 tests/test_campaign_team.py out/patched.swf
python3 tests/test_boss_map.py
python3 tests/test_campaign_observed.py out/patched.swf
python3 tests/test_campaign_matrix.py
python3 tests/test_campaign_revive.py out/patched.swf
python3 tests/test_campaign_loot.py out/patched.swf
echo "== tests/test_box_atomic.py"
python3 tests/test_box_atomic.py
echo "== tests/test_base_atomic.py"
python3 tests/test_base_atomic.py
python3 tests/test_greensock_repeat.py out/patched.swf
python3 tests/test_triple_eclipse.py out/patched.swf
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
# The APK is deliberately offline: even native ad/analytics SDKs cannot
# open sockets. Local game assets and guest saves remain unchanged.
m, internet = re.subn(r'^\s*<uses-permission android:name="android.permission.INTERNET"\s*/>\s*\n','\n',m,flags=re.M)
if internet != 1:
    raise ValueError("Unexpected original INTERNET permission")
open(p, "w", encoding="utf-8").write(m)
for f in glob.glob(src + "/res/values*/strings.xml"):
    s = open(f, encoding="utf-8").read()
    open(f, "w", encoding="utf-8").write(s.replace(">Super Mechs<", ">Mechs Offline<"))
print("пакет:", NEW)
EOF

# Свой номер версии у каждой сборки (из patches/rebuild.txt), чтобы не брался старый кэш
python3 - "$T/src" <<'EOF'
import re, sys
from pathlib import Path
build = int(Path("patches/rebuild.txt").read_text(encoding="utf-8").split()[-1])
p = Path(sys.argv[1]) / "apktool.yml"
s = p.read_text(encoding="utf-8")
s, a = re.subn(r"(versionCode:[ \t]*)[^\r\n]+", lambda m: m.group(1) + str(7628004 + build), s)
s, b = re.subn(r"(versionName:[ \t]*)[^\r\n]+", lambda m: m.group(1) + "7.628.4-%d" % build, s)
if (a, b) != (1, 1):
    sys.exit("версия в apktool.yml не найдена")
p.write_text(s, encoding="utf-8")
print("сборка:", build)
EOF

# AIR caches extracted content by activity metadata, not Android versionCode.
# Update only this UUID; application ID, SWF filename and Local Store remain unchanged.
python3 scripts/air_cache.py "$T/src/AndroidManifest.xml" "$T/game.swf" "$(tail -n 1 patches/rebuild.txt)"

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
echo "== tests/test_apk_art.py"
python3 tests/test_apk_art.py "$ORIG" "$T/mechs-offline.apk" "$BT/aapt2" "$(tail -n 1 patches/rebuild.txt)"
"$BT/aapt" dump badging "$T/mechs-offline.apk" | grep -E "^package|launchable|native-code"
ls -l "$T/mechs-offline.apk"

# 5) Выкладываем
gh release view build > /dev/null 2>&1 || gh release create build --title "Тестовый APK" --notes "Сборка из main" --latest=false
gh release upload build "$T/mechs-offline.apk" --clobber
echo "APK ГОТОВ"
