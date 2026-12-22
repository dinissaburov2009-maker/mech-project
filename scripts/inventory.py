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

print("=== КАТАЛОГ КЛИЕНТА (LocalItemsDB)")
for p, lines in files.items():
    if p.endswith("LocalItemsDB.as"):
        body = [l.strip() for l in lines if l.strip()]
        start = next((i for i, l in enumerate(body) if "getRawItemsArray" in l), 0)
        print("образец:", " ".join(body[start:start + 8])[:600])
        boss = [l for l in body if re.search(r"(?i)boss", l)]
        print("строк со словом boss:", len(boss))
        for l in boss[:80]:
            print(l[:200])

print("\n=== БОССЫ В database.csv")
try:
    rows = list(csv.reader(open("out/game/items/database.csv", encoding="utf-8")))
    boss = [r for r in rows[1:] if re.search(r"(?i)boss", r[1] + " " + r[5])]
    print("записей всего %d, боссов %d" % (len(rows) - 1, len(boss)))
    for r in boss:
        print(" | ".join(r[:6]))
except OSError as e:
    print(e)

print("\n=== КОД БОССА")
for p, lines in files.items():
    if p.endswith(("BMWorldMapBossData.as", "BMSinglePlayerManager.as")):
        for i, l in enumerate(lines):
            if re.search(r"getMissionBossData|missionBossData|new BMWorldMapBossData|bossID", l):
                print("%s:%d: %s" % (p.split("/")[-1], i + 1, l.strip()[:140]))
