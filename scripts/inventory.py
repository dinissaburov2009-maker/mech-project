"""Опись: что клиент ждёт от сервера и что есть в файлах. Пишет в stdout (reports/inventory.txt)."""
import collections
import csv
import os
import re

BASE = "extracted/bmmClientCC/scripts/net/"
files = {}
for root, _, names in os.walk(BASE):
    for n in names:
        if n.endswith(".as") and n != "BMLanguageManager.as":
            p = os.path.join(root, n)
            files[p[len(BASE):]] = open(p, encoding="utf-8", errors="replace").read().split("\n")

DEF = re.compile(r"\bfunction\s+(?:get |set )?(\w+)\s*\(")


def functions(lines):
    marks = [(i, m.group(1)) for i, l in enumerate(lines) for m in [DEF.search(l)] if m]
    for k, (i, name) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        yield name, i, lines[i:end]


print("=== 1. ИМЯ И ОБУЧЕНИЕ")
want = re.compile(r"reviveTutorialLastState|doTutorialChooseName\(|doChooseName\(|\.playerName = |\.tutorialLevel = |setTutorialLevel\([^,)]*,[^,)]*,\s*true")
for p, lines in files.items():
    for name, at, body in functions(lines):
        for j, l in enumerate(body):
            if want.search(l):
                print("%s:%d %s | %s" % (p.split("/")[-1], at + j + 1, name, l.strip()[:120]))
for p, lines in files.items():
    if p.endswith("BMDataManager.as"):
        for name, at, body in functions(lines):
            if name in ("saveGuestData", "loadSharedObjectGuestData", "initializeLocalMode", "isAutopilotAllowed"):
                print("--- %s %d" % (name, at + 1))
                for j, l in enumerate(body):
                    if name == "isAutopilotAllowed" and l.strip() not in ("", "{", "}") or re.search(r"(?i)playerName|\.name\b|tutorialLevel|reviveTutorial", l):
                        print("%d: %s" % (at + j + 1, l.strip()[:140]))

print("\n=== 2. ЧТО СЕРВЕР ПРИСЫЛАЕТ ПРИ ВХОДЕ (ключи по функциям)")
for p, lines in files.items():
    if p.endswith("BMSocketManager.as"):
        for name, at, body in functions(lines):
            if name.startswith("doGetInitialData"):
                text = "\n".join(body)
                keys = sorted(set(re.findall(r"(?:param\d|_loc\d+_)\.(\w+)|(?:param\d|_loc\d+_)\[\"(\w+)\"\]", text)))
                print("--- %s: %s" % (name, " ".join(a or b for a, b in keys)[:2500]))

print("\n=== 3. getGeneralSetting (ключ = значение без сервера)")
settings = {}
for p, lines in files.items():
    for l in lines:
        for key, default in re.findall(r"getGeneralSetting\(\"(\w+)\"(?:,\s*([^,()]+))?", l):
            settings[key] = default
for key in sorted(settings):
    print("%s=%s" % (key, settings[key]))

print("\n=== 4. КАТАЛОГ ПРЕДМЕТОВ")
local = [p for p in files if p.endswith("LocalItemsDB.as")]
if local:
    types = collections.Counter(re.findall(r"[\"']?type[\"']?\s*:\s*[\"'](\w+)[\"']", "\n".join(files[local[0]])))
    print("LocalItemsDB по type:", dict(types))
try:
    rows = list(csv.reader(open("out/game/items/database.csv", encoding="utf-8")))
    print("database.csv: записей", len(rows) - 1, "колонки", rows[0])
except OSError as e:
    print(e)
for root, _, names in os.walk("out/game/items/boss"):
    print("картинки боссов:", len(names), " ".join(sorted(names))[:1500])
