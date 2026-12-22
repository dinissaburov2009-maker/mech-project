#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Последняя пересборка: выгрузка игры по папкам.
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
