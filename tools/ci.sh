#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Последняя пересборка: сопоставление картинок с базой предметов.
set -u
mkdir -p reports out ffdec flex
touch out/.keep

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

# 2б) Выгрузка оригинала по папкам: out/game/<SWF>/<тип>. Делается один раз.
# Чтобы выгрузить заново, удалить out/game/README.md.
if [ ! -f out/game/README.md ] && [ -f ffdec/ffdec.jar ]; then
  : > reports/export.txt
  export_ok=1
  for swf in raw_assets/*.swf; do
    name=$(basename "$swf" .swf)
    rm -rf "out/game/$name"
    mkdir -p "out/game/$name"
    timeout 600 java -Djava.awt.headless=true -Xmx4g -jar ffdec/ffdec.jar \
      -export script,image,shape,morphshape,text,font,sound,binaryData,symbolClass \
      "out/game/$name" "$swf" > /tmp/export.log 2>&1
    code=$?
    [ "$code" -eq 0 ] || export_ok=0
    echo "$name exit=$code files=$(find "out/game/$name" -type f | wc -l) size=$(du -sh "out/game/$name" | cut -f1)" >> reports/export.txt
    tail -5 /tmp/export.log >> reports/export.txt
  done
  # GitHub не принимает файлы больше 100 МБ
  find out/game -type f -size +90M -print -delete >> reports/export.txt
  if [ "$export_ok" -eq 1 ]; then
    cat > out/game/README.md <<'EOF'
# Оригинал Super Mechs по папкам (APK 7.628.4)
out/game/<имя SWF>/<тип>: scripts, images, shapes, morphshapes, texts, fonts, sounds, binaryData, symbolClass.
Выгружено из raw_assets/ без наших патчей. Правки здесь в игру пока НЕ попадают.
EOF
  fi
fi

# 2в) Картинки с названиями: out/game/items/<библиотека>/<имя класса>.png
# Готовые не трогает, догружает недостающие. Метка .done2 — чтобы не повторять.
if [ ! -f out/game/items/.done2 ] && [ -f ffdec/ffdec.jar ]; then
python3 - > reports/items.txt 2>&1 <<'EOF'
import collections, csv, glob, os, re, shutil, subprocess, time
start = time.time()
rows, errors = [], []

def export(lib, ids, names, dest):
    if time.time() - start > 1200:
        return
    tmp = "/tmp/items_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    p = subprocess.run(["timeout", "120", "java", "-Djava.awt.headless=true", "-Xmx4g",
        "-jar", "ffdec/ffdec.jar", "-format", "sprite:png", "-select", "1",
        "-selectid", ",".join(ids), "-export", "sprite", tmp,
        "raw_assets/%s.swf" % lib], capture_output=True, text=True)
    for png in glob.glob(tmp + "/**/1.png", recursive=True):
        m = re.search(r"DefineSprite_(\d+)", png)
        if m and m.group(1) in names:
            shutil.copy(png, "%s/%s.png" % (dest, names[m.group(1)]))
    left = [i for i in ids if not os.path.exists("%s/%s.png" % (dest, names[i]))]
    if not left or p.returncode == 0:
        return
    if len(ids) == 1:
        errors.append("%s %s: %s" % (lib, names[ids[0]], (p.stdout + p.stderr)[-200:].replace("\n", " ")))
        return
    half = (len(left) + 1) // 2
    for part in (left[:half], left[half:]):
        if part:
            export(lib, part, names, dest)

for lib in ("itemsLibrary1", "itemsLibrary2", "itemsLibrary3"):
    names = {}
    with open("out/game/%s/symbolClass/symbols.csv" % lib, encoding="utf-8") as f:
        for r in csv.reader(f, delimiter=";"):
            if len(r) >= 2 and r[0] != "0":
                names[r[0]] = r[1].split(".")[-1]
    dest = "out/game/items/" + lib
    os.makedirs(dest, exist_ok=True)
    todo = [i for i, n in names.items() if not os.path.exists("%s/%s.png" % (dest, n))]
    for k in range(0, len(todo), 60):
        export(lib, todo[k:k + 60], names, dest)
    for i, n in names.items():
        ok = os.path.exists("%s/%s.png" % (dest, n))
        rows.append((lib, i, n, "yes" if ok else "no"))
    print("%s classes=%d pictures=%d" % (lib, len(names), sum(1 for r in rows if r[0] == lib and r[3] == "yes")))

service = re.compile(r"^(subType_|interface_|mc|missing|clanBoss|missionAvatar|grp)")
parts, items = collections.Counter(), set()
for _, _, n, _ in rows:
    if service.match(n):
        continue
    core = re.sub(r"^(kit|module|perk)_", "", n)
    m = re.search(r"_([A-Za-z]+)$", core)
    if m:
        parts[m.group(1)] += 1
    else:
        items.add(n)
kits = {n for n in items if n.startswith("kit_")}
perks = {n for n in items if n.startswith("perk_")}
gear = items - kits - perks
print("Всего классов:", len(rows), "с картинкой:", sum(1 for r in rows if r[3] == "yes"))
print("Снаряжение (с вариантами редкости):", len(gear))
print("Снаряжение без вариантов A-E:", len({re.sub(r"(?<=\d)[A-E]$", "", n) for n in gear}))
print("Киты:", len(kits), "Перки:", len(perks))
print("Детали и тени по суффиксам:", parts.most_common(25))
print("Ошибок:", len(errors))
print("\n".join(errors[:20]))
with open("out/game/items/list.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(("library", "id", "name", "picture"))
    w.writerows(rows)
open("out/game/items/.done2", "w").close()
EOF
fi

# 2г) Сопоставление с фанатской базой ctrlraul (legacy) по имени картинки.
# Результат: out/game/items/database.csv и галерея out/game/items/index.html
if [ ! -f out/game/items/database.csv ] && [ -f out/game/items/list.csv ]; then
python3 - > reports/match.txt 2>&1 <<'EOF'
import csv, html, json, urllib.request
URL = "https://gist.github.com/ctrlraul/f39e6637b5fbda1f7d4e58fb50c0399e/raw/8c6aedc17144cd90712a581a8475a825bc1fe657/legacy-items-pack.json"
raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "mech-project"}), timeout=60).read()
pack = json.loads(raw)
with open("out/game/items/legacy-pack.json", "wb") as f:
    f.write(raw)
with open("out/game/items/list.csv", encoding="utf-8") as f:
    ours = {r["name"]: r for r in csv.DictReader(f) if r["picture"] == "yes"}
rows, cards, missing = [], [], []
for it in pack["items"]:
    cls = it["image"].split("%")[-1].rsplit(".", 1)[0]
    o = ours.get(cls)
    path = "%s/%s.png" % (o["library"], cls) if o else ""
    if not o:
        missing.append("%s %s (%s)" % (it["id"], it["name"], cls))
    rows.append((it["id"], it["name"], it["type"], it["element"], cls, path,
                 json.dumps(it.get("stats", {}), separators=(",", ":"))))
    img = '<img loading="lazy" src="%s">' % html.escape(path) if path else "<i>нет картинки</i>"
    cards.append('<div data-s="%s">%s<b>%s</b><small>%s<br>%s</small></div>' % (
        html.escape(("%s %s %s" % (it["name"], it["type"], cls)).lower()), img,
        html.escape(it["name"]), html.escape(it["type"]), html.escape(cls)))
with open("out/game/items/database.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(("id", "name", "type", "element", "class", "picture", "stats"))
    w.writerows(rows)
page = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Предметы</title><style>body{margin:8px;background:#121b28;color:#fff;font:14px sans-serif}
input{width:100%;box-sizing:border-box;padding:10px;margin-bottom:8px}main{display:flex;flex-wrap:wrap;gap:6px}
div{width:140px;background:#202c3e;padding:6px;text-align:center;overflow-wrap:anywhere}div[hidden]{display:none}
img{width:120px;height:100px;object-fit:contain}b,small{display:block}</style>
<input placeholder="Поиск: название, тип или класс"><main>""" + "".join(cards) + """</main>
<script>const q=document.querySelector('input');q.oninput=()=>{for(const d of document.querySelectorAll('div'))d.hidden=!d.dataset.s.includes(q.value.toLowerCase())}</script>"""
with open("out/game/items/index.html", "w", encoding="utf-8") as f:
    f.write(page)
print("В базе:", len(rows), "совпало:", len(rows) - len(missing), "не нашлось:", len(missing))
print("\n".join(missing[:60]))
used = {r[4] for r in rows}
print("Наших картинок без записи в базе:", sum(1 for n in ours if n not in used))
EOF
fi

# 3) Заглушки + out/patched.swf, затем правки байткода
python3 tools/stubs_more.py > reports/build_patched.txt 2>&1
echo "exit=$?" >> reports/build_patched.txt
python3 scripts/patch_code.py >> reports/build_patched.txt 2>&1
echo "patch_exit=$?" >> reports/build_patched.txt
python3 scripts/patch_unlock.py >> reports/build_patched.txt 2>&1
echo "unlock_exit=$?" >> reports/build_patched.txt
python3 scripts/patch_trace.py >> reports/build_patched.txt 2>&1
echo "trace_exit=$?" >> reports/build_patched.txt
python3 tools/local_campaign.py >> reports/build_patched.txt 2>&1 || { echo "local_campaign failed" >> reports/build_patched.txt; exit 1; }
python3 tests/economy.py >> reports/build_patched.txt 2>&1 || { echo "economy tests failed" >> reports/build_patched.txt; exit 1; }
echo "campaign_exit=0" >> reports/build_patched.txt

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
echo "ci.sh завершён" >> reports/ffdec_status.txt
