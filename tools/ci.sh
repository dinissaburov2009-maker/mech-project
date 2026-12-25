#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Разовые выгрузки out/game и базы предметов уже сделаны; их код — в истории (коммит d6f2128).
set -u
mkdir -p reports out ffdec flex
touch out/.keep

# 0) Опись original_server_data.json: структура и образцы значений
python3 - > reports/server_data.txt 2>&1 <<'EOF'
import json, re
raw = open("original_server_data.json", encoding="utf-8-sig", errors="replace").read()
print("символов:", len(raw))
try:
    data = json.loads(raw)
except Exception as e:
    print("не JSON:", e)
    print(raw[:3000])
    raise SystemExit(0)
secret = re.compile(r"token|pass|session|mail|secret|auth", re.I)
left = [350]
def out(s):
    if left[0] > 0:
        print(s[:200])
    left[0] -= 1
def walk(v, name, d):
    pad = "  " * d
    if secret.search(name):
        out(pad + name + ": <скрыто>")
    elif isinstance(v, dict):
        out("%s%s: {%d}" % (pad, name, len(v)))
        keys = list(v)
        if len(keys) > 8 and (all(k.isdigit() for k in keys) or len(keys) > 60):
            out(pad + "  ключи: " + ", ".join(keys[:30]))
            keys = keys[:2]
        if d < 5:
            for k in keys:
                walk(v[k], k, d + 1)
    elif isinstance(v, list):
        out("%s%s: [%d]" % (pad, name, len(v)))
        if d < 5:
            for i, x in enumerate(v[:2]):
                walk(x, str(i), d + 1)
    else:
        out("%s%s = %r" % (pad, name, v if not isinstance(v, str) else v[:80]))
if isinstance(data, dict):
    print("разделы:", ", ".join(list(data)[:100]))
walk(data, "root", 0)
print("### ключи про кампанию и награды")
seen = {}
def find(v, path):
    if isinstance(v, dict):
        for k, x in v.items():
            p = path + "." + ("#" if k.isdigit() else k)
            if re.search(r"mission|campaign|reward|map|stage|boss|level|fuel|energy", k, re.I):
                seen.setdefault(p, json.dumps(x, ensure_ascii=False)[:160])
            find(x, p)
    elif isinstance(v, list):
        for x in v:
            find(x, path + "[]")
find(data, "")
for p, s in list(seen.items())[:120]:
    print(p, "=", s)
EOF

# 0б) Сравнение двух записей: original_server_data.json и reports/capture.zip
python3 - > reports/server_compare.txt 2>&1 <<'EOF'
import json, re, zipfile
old = json.load(open("original_server_data.json", encoding="utf-8-sig"))
with zipfile.ZipFile("reports/capture.zip") as z:
    name = [n for n in z.namelist() if n.endswith(".json")][0]
    new = json.loads(z.read(name).decode("utf-8-sig"))
secret = re.compile(r"session|passw|e?mail|secret|auth|accesstoken|deviceid", re.I)
def clip(v, n=120):
    return json.dumps(v, ensure_ascii=False, sort_keys=True)[:n]
def norm(v):
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return v
    if isinstance(v, dict):
        return {k: norm(x) for k, x in v.items()}
    if isinstance(v, list):
        return [norm(x) for x in v]
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v
def find(v, key):
    if isinstance(v, dict):
        if key in v:
            return v[key]
        v = list(v.values())
    if isinstance(v, list):
        for x in v:
            r = find(x, key)
            if r is not None:
                return r
    return None
def diff(title, a, b):
    print("\n### " + title)
    if a is None or b is None:
        print("json 7610:", "нет" if a is None else "есть", "| capture:", "нет" if b is None else "есть")
        return
    a, b = norm(a), norm(b)
    if a == b:
        print("совпадает")
        return
    if not (isinstance(a, dict) and isinstance(b, dict)):
        print("РАЗНОЕ\n  json:   ", clip(a), "\n  capture:", clip(b))
        return
    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    print("только в json (%d): %s" % (len(only_a), ", ".join(only_a[:60])))
    print("только в capture (%d): %s" % (len(only_b), ", ".join(only_b[:60])))
    print("расходятся (%d):" % len(changed))
    for k in changed[:40]:
        if not secret.search(k):
            print("  %s: %s -> %s" % (k, clip(a[k], 70), clip(b[k], 70)))
print("файл в архиве:", name)
print("разделы capture:", ", ".join(new))
for key in ("generalSettings", "experience", "questsData", "raidData", "gachaMachinesData", "boosts", "missionBossData", "tokenPackages"):
    diff(key, find(old, key), find(new.get("initial", new), key))

print("\n### структура capture (для подачи в клиент)")
left = [300]
def walk(v, key, d):
    if left[0] <= 0:
        return
    left[0] -= 1
    pad = "  " * d
    if secret.search(key):
        print(pad + key + ": <скрыто>")
    elif isinstance(v, dict):
        print("%s%s: {%d}" % (pad, key, len(v)))
        if d < 4:
            keys = list(v)
            if len(keys) > 20 or all(k.isdigit() for k in keys):
                keys = keys[:2]
            for k in keys:
                walk(v[k], k, d + 1)
    elif isinstance(v, list):
        print("%s%s: [%d]" % (pad, key, len(v)))
        if d < 4:
            for i, x in enumerate(v[:2]):
                walk(x, str(i), d + 1)
    else:
        print("%s%s = %s" % (pad, key, clip(v, 80)))
events = new.get("events", [])
walk(events, "events", 0)
left[0] = 120
walk(new.get("initial"), "initial", 0)
EOF

# 1) Анализ недостающих классов
python3 tools/analyze_imports.py > reports/analyze_log.txt 2>&1
sed '/^## D\./,$d' reports/missing_classes.md > reports/missing_summary.md

# 2) FFDec
: > reports/ffdec_status.txt
if [ ! -f ffdec/ffdec.jar ]; then
  gh release download --repo jindrapetrik/jpexs-decompiler --pattern 'ffdec_[0-9]*[0-9].zip' --dir ffdec >> reports/ffdec_status.txt 2>&1
  (cd ffdec && unzip -q -o ffdec_[0-9]*[0-9].zip) >> reports/ffdec_status.txt 2>&1
fi
ls ffdec | head -30 >> reports/ffdec_status.txt 2>&1
java -version >> reports/ffdec_status.txt 2>&1
(java -Djava.awt.headless=true -jar ffdec/ffdec.jar -help 2>&1 | head -300) > reports/ffdec_help.txt

# 2б) Папки предметов, фоны, анимации (делается один раз)
if [ ! -f out/game/animations/.done ] && [ -f ffdec/ffdec.jar ]; then
  python3 tools/assets.py > reports/assets.txt 2>&1
fi

# 2в) Опись серверных зависимостей
python3 scripts/inventory.py > reports/inventory.txt 2>&1
# 2г) Переключатели функций
python3 scripts/find_flags.py > reports/flags.txt 2>&1
# 2д) Разбор оригинального APK из релиза apk
python3 scripts/apk_info.py > reports/apk.txt 2>&1

# 3) Заглушки + out/patched.swf, затем правки байткода
# playerglobal качаем заранее: raw.githubusercontent иногда отвечает 429
PG=fef560243029214656d83fc673be0267a1ea0816
for url in \
  "https://raw.githubusercontent.com/nexussays/playerglobal/$PG/30.0/playerglobal.swc" \
  "https://cdn.jsdelivr.net/gh/nexussays/playerglobal@$PG/30.0/playerglobal.swc"; do
  curl -fsSL --retry 5 --retry-delay 20 --retry-all-errors -o flex/playerglobal.swc "$url" && break
  rm -f flex/playerglobal.swc
done

# При любой ошибке сборки возвращаем прежний patched.swf, чтобы не закоммитить половину правок
fail() {
  echo "СБОРКА УПАЛА: $1. out/patched.swf не менялся" >> reports/build_patched.txt
  git checkout -q HEAD -- out/patched.swf
  exit 1
}
step() {
  label="$1"; shift
  "$@" >> reports/build_patched.txt 2>&1
  rc=$?
  echo "$label=$rc" >> reports/build_patched.txt
  [ "$rc" -eq 0 ] || fail "$*"
}
: > reports/build_patched.txt
step exit python3 tools/stubs_more.py
step patch_exit python3 scripts/patch_code.py
step unlock_exit python3 scripts/patch_unlock.py
step trace_exit python3 scripts/patch_trace.py
step local_exit python3 tools/local_campaign.py
step boss_exit python3 scripts/fix_boss.py
step upgrade_exit python3 scripts/fix_upgrade.py
step offers_exit python3 scripts/fix_offers.py
step menu_exit python3 scripts/fix_menu.py
step tutorial_exit python3 scripts/fix_tutorial.py
step features_exit python3 scripts/fix_features.py
step base_exit python3 scripts/fix_admin.py --base-only
step campaign_exit python3 tests/economy.py
step weight_exit python3 tests/test_weight_overload.py out/patched.swf

# 4) Вырезки: награды и сборки противников
python3 - > reports/extract.txt 2>&1 <<'EOF'
import os, re
base = "extracted/bmmClientCC/scripts/net/battleMechsMulti/"
func = re.compile(r"\s*(public|private|protected|override|internal)\b.*function ")
def read(p):
    return open(base + p, encoding="utf-8", errors="replace").read().split("\n")
def show(p, a, b):
    l = read(p)
    print("##### %s %d-%d" % (p, a, b))
    for i in range(a, min(b, len(l)) + 1):
        if l[i - 1].strip() not in ("", "{", "}"):
            print("%d: %s" % (i, l[i - 1].strip()[:160]))
D = "managers/BMDataManager.as"
show(D, 4095, 4150)
show(D, 10448, 10475)
for root, _, names in os.walk(base):
    for n in sorted(names):
        p = os.path.join(root, n)[len(base):]
        if n == "BMRewardRange.as":
            l = read(p)
            for i, line in enumerate(l):
                if re.search(r"function BMRewardRange\b", line):
                    show(p, i + 1, i + 40)
        if n.endswith(".as"):
            for i, line in enumerate(read(p)):
                if re.search(r"setComputerMechStructures\(|\.computerMechStructures = |startBattleVSComputer\(", line) or (n == "BMDataManager.as" and 10430 < i < 10457 and func.match(line)):
                    print("ВЫЗОВ %s:%d: %s" % (p, i + 1, line.strip()[:170]))
EOF

# 4б) Вырезка: функции, где упоминается автобой (карта миссии и бой идут первыми)
python3 - > reports/autoplay.txt 2>&1 <<'EOF'
import os, re
base = "extracted/bmmClientCC/scripts/net/battleMechsMulti/"
func = re.compile(r"\s*(public|private|protected|override|internal)\b.*function ")
word = re.compile(r"auto_?(pilot|play)", re.I)
paths = [os.path.join(r, n) for r, _, ns in os.walk(base) for n in ns if n.endswith(".as")]
paths.sort(key=lambda p: (not re.search(r"MissionBaseMap|BMDataManager|Auto", p), p))
left = 500
for path in paths:
    lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
    starts = [i for i, s in enumerate(lines) if func.match(s)]
    for a, b in zip(starts, starts[1:] + [len(lines)]):
        if left <= 0 or not any(word.search(s) for s in lines[a:b]):
            continue
        body = [(i + 1, lines[i].strip()) for i in range(a, b) if lines[i].strip() not in ("", "{", "}")][:45]
        print("##### %s" % path[len(base):])
        for i, s in body:
            print("%d: %s" % (i, s[:150]))
        left -= len(body)
EOF

# 5) Тестовый APK в релиз build. Ошибка здесь не ломает веб-сборку
bash scripts/apk_build.sh > reports/apk_build.txt 2>&1
echo "apk_exit=$?" >> reports/apk_build.txt
echo "ci.sh завершён" >> reports/ffdec_status.txt
