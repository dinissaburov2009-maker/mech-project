#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Разовые выгрузки out/game и базы предметов уже сделаны; их код — в истории (коммит d6f2128).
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

# 2б) Папки предметов, фоны, анимации (делается один раз)
if [ ! -f out/game/animations/.done ] && [ -f ffdec/ffdec.jar ]; then
  python3 tools/assets.py > reports/assets.txt 2>&1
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
