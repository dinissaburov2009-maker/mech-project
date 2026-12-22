"""Ищет переключатели функций, которые без сервера остаются выключенными.

Печатает: 1) разбор общих настроек из ответа сервера, 2) объявления Boolean-флагов
по ключевым словам, 3) сколько раз и где каждый из них читается.
"""
import os
import re

BASE = "extracted/bmmClientCC/scripts/net/battleMechsMulti/"
KEY = re.compile(r"enable|allow|show|use|auto|speed|compar|detail|effect|gameplay|icon|new", re.I)
DECL = re.compile(r"\b(?:var|function get)\s+(\w+)\s*(?:\(\))?\s*:\s*Boolean")

files = {}
for root, _, names in os.walk(BASE):
    for n in names:
        if n.endswith(".as"):
            p = os.path.join(root, n)
            files[p[len(BASE):]] = open(p, encoding="utf-8", errors="replace").read().split("\n")

print("=== РАЗБОР НАСТРОЕК СЕРВЕРА ===")
lines = files.get("managers/BMSocketManager.as", [])
inside = False
for i, line in enumerate(lines, 1):
    if "function doGetInitialData_setGeneralParameters" in line:
        inside = True
    elif inside and re.match(r"\s*(public|private|protected|internal)\b.*function ", line):
        break
    if inside and line.strip() not in ("", "{", "}"):
        print("%d: %s" % (i, line.strip()[:170]))

print("=== ФЛАГИ ===")
flags = {}
for path, body in sorted(files.items()):
    for i, line in enumerate(body, 1):
        m = DECL.search(line)
        if m and KEY.search(m.group(1)):
            flags.setdefault(m.group(1), []).append("%s:%d: %s" % (path, i, line.strip()[:120]))

for name, decls in sorted(flags.items()):
    word = re.compile(r"\b%s\b" % name)
    uses = ["%s:%d" % (p, i) for p, b in sorted(files.items())
            for i, line in enumerate(b, 1) if word.search(line)]
    print("## %s (упоминаний %d)" % (name, len(uses)))
    print("\n".join(decls[:3]))
    print("   " + ", ".join(uses[:8]))
