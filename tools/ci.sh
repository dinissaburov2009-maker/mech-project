#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Последняя пересборка: вырезки кода про уровень.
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
import re
base = "extracted/bmmClientCC/scripts/net/battleMechsMulti/"
files = ["managers/BMDataManager.as", "mobiles/BMPlayerProfile.as", "managers/BMTutorialManager.as"]
func = re.compile(r"\s*(public|private|protected|override|internal)\b.*function ")
for path in files:
    lines = open(base + path, encoding="utf-8", errors="replace").read().split("\n")
    print("##### " + path)
    # функции про открытие слотов и уровень целиком
    for i, line in enumerate(lines):
        if re.search(r"function (get |set )?(getEquipmentUnlockByLevel|level|xp|\w*[Ll]evelBy\w*|\w*EquipmentUnlock\w*)\b", line):
            print("===== строка %d" % (i + 1))
            print(line)
            for body in lines[i + 1:i + 60]:
                if func.match(body):
                    break
                print(body)
    # все строки, где уровень или таблица открытия заполняются
    print("===== присваивания")
    name = "?"
    for i, line in enumerate(lines):
        if func.match(line):
            name = line.strip()
        if re.search(r"equipmentUnlockDB\b.*=[^=]|\bequipmentUnlockDB =|\.level = |\blevelDB\b.*=[^=]|\b_level = ", line):
            print("%d: %s   <<< %s" % (i + 1, line.strip(), name))
EOF
echo "ci.sh завершён" >> reports/ffdec_status.txt
