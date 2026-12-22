"""Все обращения к getGeneralSetting и то, что управляет автобоем, скоростью и сравнением."""
import os
import re

BASE = "extracted/bmmClientCC/scripts/net/battleMechsMulti/"
FUNC = re.compile(r"\s*(override\s+)?(public|private|protected|internal)\b.*\bfunction\b")
LINE = re.compile(r"getGeneralSetting\(|[Aa]utoplayAndGameSpeed\w*(\.visible|\s*=)|useItemComparison|BMItemComparisonPanel\.|"
                  r"showItemComparison|useDetailedStats|detailedStats", re.I)
BODY = re.compile(r"function (useMissionGameplayImprovements|refreshAutoplayAndGameSpeed\w*)\b")

for root, _, names in os.walk(BASE):
    for n in sorted(names):
        if not n.endswith(".as"):
            continue
        path = os.path.join(root, n)
        short = path[len(BASE):]
        body = open(path, encoding="utf-8", errors="replace").read().split("\n")
        func = ""
        for i, line in enumerate(body):
            if FUNC.match(line):
                func = line.strip()[:90]
            if BODY.search(line):
                for k in range(i, min(i + 25, len(body))):
                    if body[k].strip() not in ("", "{", "}"):
                        print("ТЕЛО %s:%d: %s" % (short, k + 1, body[k].strip()[:170]))
            elif LINE.search(line) and not line.lstrip().startswith("import"):
                print("%s:%d [%s] %s" % (short, i + 1, func, line.strip()[:150]))
