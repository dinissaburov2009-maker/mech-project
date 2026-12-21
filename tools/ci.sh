#!/usr/bin/env bash
# Вся логика CI здесь (редактирует Claude через коннектор). YAML только запускает этот файл.
# Два коммита в tools/ подряд не делать: параллельные запуски конфликтуют при git push.
# Workflow не следит за scripts/: после правки scripts/patch_code.py нужен коммит в tools/.
# В отчёте reports/build_patched.txt должны быть и exit=0, и patch_exit=0.
# Последняя пересборка: бой в кампании без таблицы с сервера.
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

# 4) Вырезки: где ещё используется таблица кампании, которой без сервера нет
grep -rn "campaignMissionRewardsRepository\." extracted/bmmClientCC/scripts/net/battleMechsMulti/ \
  | sed 's#^extracted/bmmClientCC/scripts/net/battleMechsMulti/##' | cut -c1-220 > reports/extract.txt
echo "ci.sh завершён" >> reports/ffdec_status.txt
