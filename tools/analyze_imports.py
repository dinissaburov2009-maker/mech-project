#!/usr/bin/env python3
"""Анализ декомпилированного клиента: какие классы НЕ определены в SWF (ANE, сторонние SDK и т.п.).
Результат: reports/missing_classes.md
"""
import os, re, collections

ROOT = 'extracted/bmmClientCC/scripts'
OUT_DIR = 'reports'
os.makedirs(OUT_DIR, exist_ok=True)

have = set()          # полные имена классов, которые есть в SWF (по файлам .as)
have_simple = set()
files = []
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        if f.endswith('.as'):
            path = os.path.join(dp, f)
            rel = os.path.relpath(path, ROOT)[:-3].replace(os.sep, '.')
            have.add(rel)
            have_simple.add(rel.split('.')[-1])
            files.append((rel, path))

IMPORT = re.compile(r'^\s*import\s+([\w.*]+)\s*;', re.M)
missing = collections.defaultdict(set)      # полное имя -> файлы, где импортируется
imported_simple = set()
texts = {}
for rel, path in files:
    t = open(path, encoding='utf-8', errors='replace').read()
    texts[rel] = t
    for m in IMPORT.finditer(t):
        q = m.group(1)
        imported_simple.add(q.split('.')[-1])
        if q.endswith('*') or q in have:
            continue
        missing[q].add(rel)

BUILTIN = set('''Object String Number int uint Boolean Array Vector Function Class Date XML XMLList RegExp Math
Error ArgumentError TypeError RangeError ReferenceError SecurityError VerifyError EvalError URIError DefinitionError
UninitializedError Namespace QName JSON Infinity NaN Dictionary ByteArray void Void Null'''.split())

# имена без импорта (верхний уровень, тот же пакет): new X( / :X / is X / as X / X.CONST
TOK = re.compile(r'(?:\bnew\s+|:\s*|\bis\s+|\bas\s+)([A-Z]\w+)\b|\b([A-Z]\w+)\.[A-Za-z_]')
unres = collections.defaultdict(set)
for rel, t in texts.items():
    for m in TOK.finditer(t):
        n = m.group(1) or m.group(2)
        if n in BUILTIN or n in have_simple or n in imported_simple:
            continue
        unres[n].add(rel)

def usages(simple, limit=12):
    pat = re.compile(r'\b' + re.escape(simple) + r'\b')
    out = []
    for rel, t in texts.items():
        for i, line in enumerate(t.split('\n')):
            if pat.search(line) and not line.strip().startswith('import '):
                out.append('%s:%d: %s' % (rel, i + 1, line.strip()[:160]))
                if len(out) >= limit:
                    return out
    return out

lines = []
lines.append('# Недостающие классы (нет в SWF)\n')
lines.append('Всего .as-файлов: %d\n' % len(files))

ane = {q: f for q, f in missing.items() if not q.startswith(('flash.', 'fl.', 'mx.'))}
fl = {q: f for q, f in missing.items() if q.startswith(('flash.', 'fl.', 'mx.'))}

lines.append('\n## A. Импортируются, но не определены в SWF (кроме flash/fl/mx): %d\n' % len(ane))
for q in sorted(ane):
    lines.append('- `%s` — файлов: %d (напр. %s)' % (q, len(ane[q]), sorted(ane[q])[0]))

lines.append('\n## B. Без импорта, не найдены нигде (верхний уровень / тот же пакет): %d\n' % len(unres))
for n in sorted(unres):
    lines.append('- `%s` — файлов: %d (напр. %s)' % (n, len(unres[n]), sorted(unres[n])[0]))

lines.append('\n## C. Встроенные flash.*/fl.*/mx.* без исходника в репо (проверить на поддержку в Ruffle): %d\n' % len(fl))
for q in sorted(fl):
    lines.append('- `%s` — файлов: %d' % (q, len(fl[q])))

lines.append('\n## D. Как используются классы из A и B (до 12 строк на класс)\n')
for key in sorted(set([q.split('.')[-1] for q in ane] + list(unres))):
    lines.append('\n### %s' % key)
    for u in usages(key):
        lines.append('    ' + u)

open(os.path.join(OUT_DIR, 'missing_classes.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('готово: reports/missing_classes.md, A=%d B=%d C=%d' % (len(ane), len(unres), len(fl)))
