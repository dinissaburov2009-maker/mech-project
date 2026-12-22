#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Последняя пересборка: картинки предметов с названиями.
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

# 2в) Картинки предметов с названиями: out/game/items/<библиотека>/<имя класса>.png
if [ ! -f out/game/items/list.csv ] && [ -f ffdec/ffdec.jar ]; then
python3 - > reports/items.txt 2>&1 <<'EOF'
import collections, csv, glob, os, re, shutil, subprocess
rows, groups = [], collections.Counter()
for lib in ("itemsLibrary1", "itemsLibrary2", "itemsLibrary3"):
    names = {}
    with open("out/game/%s/symbolClass/symbols.csv" % lib, encoding="utf-8") as f:
        for r in csv.reader(f, delimiter=";"):
            if len(r) >= 2 and r[0] != "0":
                names[r[0]] = r[1].split(".")[-1]
    tmp, dest = "/tmp/items_" + lib, "out/game/items/" + lib
    os.makedirs(dest, exist_ok=True)
    p = subprocess.run(["timeout", "900", "java", "-Djava.awt.headless=true", "-Xmx4g",
        "-jar", "ffdec/ffdec.jar", "-format", "sprite:png", "-select", "1",
        "-selectid", ",".join(names), "-export", "sprite", tmp,
        "raw_assets/%s.swf" % lib], capture_output=True, text=True)
    done = {}
    for png in glob.glob(tmp + "/**/1.png", recursive=True):
        m = re.search(r"DefineSprite_(\d+)", png)
        if m and m.group(1) in names:
            shutil.copy(png, "%s/%s.png" % (dest, names[m.group(1)]))
            done[m.group(1)] = True
    for i, n in names.items():
        ok = i in done
        rows.append((lib, i, n, "yes" if ok else "no"))
        g = re.match(r"(subType|interface|kit|module|perk)?_?[A-Za-z]*", n).group(0)
        groups[g] += 1
    print("%s exit=%d classes=%d pictures=%d" % (lib, p.returncode, len(names), len(done)))
    if not done:
        print((p.stdout + p.stderr)[-1500:])
if any(r[3] == "yes" for r in rows):
    with open("out/game/items/list.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(("library", "id", "name", "picture"))
        w.writerows(rows)
print("Всего классов:", len(rows))
for g, c in sorted(groups.items()):
    print(c, g)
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
