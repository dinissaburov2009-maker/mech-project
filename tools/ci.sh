#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Последняя пересборка: вырезки кода про уровень и дрон в обучении.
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
func = re.compile(r"\s*(public|private|protected|override|internal)\b.*function ")
# где по всему коду задаётся уровень, таблица открытия и проверяется замок
pat = re.compile(r"createEquipmentUnlockedDB|initializeLocalMode|createProfile\(|myProfile\.level =|makeSurePlayerCanEquip|function isEquipmentLocked")
print("##### поиск по всем файлам")
for root, _, names in os.walk(base):
    for n in sorted(names):
        if not n.endswith(".as"):
            continue
        p = os.path.join(root, n)
        name = "?"
        for i, line in enumerate(open(p, encoding="utf-8", errors="replace").read().split("\n")):
            if func.match(line):
                name = line.strip()[:80]
            if pat.search(line):
                print("%s:%d: %s   <<< %s" % (p[len(base):], i + 1, line.strip()[:160], name))

lines = open(base + "managers/BMDataManager.as", encoding="utf-8", errors="replace").read().split("\n")
for a, b in ((1780, 1990), (2215, 2250), (12320, 12365)):
    print("##### BMDataManager.as %d-%d" % (a, b))
    for i in range(a, b + 1):
        print("%d: %s" % (i, lines[i - 1].strip()))

print("##### обучение: дрон и уровень")
t = open(base + "managers/BMTutorialManager.as", encoding="utf-8", errors="replace").read().split("\n")
name = "?"
for i, line in enumerate(t):
    if func.match(line):
        name = line.strip()[:80]
    if re.search(r"(?i)drone|\.level\b|makeSure|\.xp\b", line):
        print("%d: %s   <<< %s" % (i + 1, line.strip()[:160], name))
EOF
echo "ci.sh завершён" >> reports/ffdec_status.txt
