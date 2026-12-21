#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Последняя пересборка: открыт слот дрона; вырезки про уровень дрона и начисление уровня.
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

# 3) Заглушки + out/patched.swf, затем правки байткода
python3 tools/stubs_more.py > reports/build_patched.txt 2>&1
echo "exit=$?" >> reports/build_patched.txt
python3 scripts/patch_code.py >> reports/build_patched.txt 2>&1
echo "patch_exit=$?" >> reports/build_patched.txt
python3 scripts/patch_unlock.py >> reports/build_patched.txt 2>&1
echo "unlock_exit=$?" >> reports/build_patched.txt
python3 scripts/patch_trace.py >> reports/build_patched.txt 2>&1
echo "trace_exit=$?" >> reports/build_patched.txt

# 4) Вырезки из больших файлов, чтобы не читать их целиком
python3 - > reports/extract.txt 2>&1 <<'EOF'
import os, re
base = "extracted/bmmClientCC/scripts/net/battleMechsMulti/"
data = open(base + "managers/BMDataManager.as", encoding="utf-8", errors="replace").read().split("\n")
print("##### уровни открытия в таблице по умолчанию")
for i, line in enumerate(data):
    if re.search(r"_loc6_\[.*\] = \{", line) and 8900 < i < 9106:
        block = " ".join(x.strip() for x in data[i:i + 5])
        print("%d: %s" % (i + 1, block[:150]))
print("##### levelUpDB")
for i in range(9190, 9210):
    print("%d: %s" % (i, data[i - 1].strip()[:160]))
print("##### где применяется новый уровень и что в верхней панели")
for root, _, names in os.walk(base):
    for n in sorted(names):
        if n.endswith(".as"):
            p = os.path.join(root, n)
            for i, line in enumerate(open(p, encoding="utf-8", errors="replace").read().split("\n")):
                if re.search(r"\.newLevel\b|\.level = \w*[Ll]evel|guestProfile\b.*=|myProfile\.level\.toString|String\(dataM\.myProfile\.level\)|text = .*myProfile\.level", line):
                    print("%s:%d: %s" % (p[len(base):], i + 1, line.strip()[:160]))
EOF
echo "ci.sh завершён" >> reports/ffdec_status.txt
