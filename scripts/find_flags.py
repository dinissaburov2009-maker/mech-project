"""Ищет переключатели функций, которые без сервера остаются выключенными.

Печатает каждую функцию, где читаются generalSettings или объявлены нужные
переключатели, и все записи в эти переключатели.
"""
import os
import re

BASE = "extracted/bmmClientCC/scripts/net/battleMechsMulti/"
FUNC = re.compile(r"\s*(override\s+)?(public|private|protected|internal)\b.*\bfunction\b")
WANT = re.compile(r"generalSettings|function get (newVisualEffects|useIconTabs|useMechsShop|shouldForceDoubleSpeed|areActionsAllowed)\b|"
                  r"_useMissionGameplayImprovements\s*=|useItemComparison\w*\s*=|BMAutoplayAndGameSpeedPanel\(|"
                  r"\.(autoplay|gameSpeed|speedPanel)\w*\.visible|_show(OnlyDiff|NextVal)\s*=")

for root, _, names in os.walk(BASE):
    for n in sorted(names):
        if not n.endswith(".as"):
            continue
        path = os.path.join(root, n)
        body = open(path, encoding="utf-8", errors="replace").read().split("\n")
        done = -1
        for i, line in enumerate(body):
            if i <= done or not WANT.search(line):
                continue
            start = i
            while start > max(0, i - 40) and not FUNC.match(body[start]):
                start -= 1
            end = i + 1
            while end < min(len(body), start + 30) and not FUNC.match(body[end]):
                end += 1
            end = max(end, i + 3)
            print("##### %s %d" % (path[len(BASE):], start + 1))
            for k in range(start, min(end, len(body))):
                if body[k].strip() not in ("", "{", "}"):
                    print("%d: %s" % (k + 1, body[k].strip()[:170]))
            done = end - 1
