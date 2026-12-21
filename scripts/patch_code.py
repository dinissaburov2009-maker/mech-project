#!/usr/bin/env python3
"""Точечные правки байткода в out/patched.swf (длина не меняется, лишнее забивается nop)."""
import re, struct, zlib

# берём read_swf и u30 из build_patched.py без запуска сборки
src = open("tools/build_patched.py", encoding="utf-8").read()
exec(src.split("usage_report()\nmake_interfaces()\ncompile_stubs()\ninject()")[0])


def enc(v):
    out = b""
    while True:
        b, v = v & 127, v >> 7
        if not v:
            return out + bytes([b])
        out += bytes([b | 128])


def multinames(abc):
    """{номер: (вид, пространство имён, имя)} для QName и Multiname."""
    p = 4
    for _ in range(2):
        n, p = u30(abc, p)
        for _ in range(max(n - 1, 0)):
            _, p = u30(abc, p)
    n, p = u30(abc, p)
    p += 8 * max(n - 1, 0)
    n, p = u30(abc, p)
    strings = [""]
    for _ in range(max(n - 1, 0)):
        size, p = u30(abc, p)
        strings.append(abc[p:p + size].decode("utf-8", "replace"))
        p += size
    n, p = u30(abc, p)
    for _ in range(max(n - 1, 0)):
        _, p = u30(abc, p + 1)
    n, p = u30(abc, p)
    for _ in range(max(n - 1, 0)):
        count, p = u30(abc, p)
        for _ in range(count):
            _, p = u30(abc, p)
    n, p = u30(abc, p)
    found = {}
    for i in range(1, n):
        kind = abc[p]
        p += 1
        if kind in (0x07, 0x0D):
            ns, p = u30(abc, p)
            x, p = u30(abc, p)
            found[i] = (kind, ns, strings[x])
        elif kind in (0x09, 0x0E):
            x, p = u30(abc, p)
            s, p = u30(abc, p)
            found[i] = (kind, s, strings[x])
        elif kind in (0x0F, 0x10, 0x1B, 0x1C):
            _, p = u30(abc, p)
        elif kind == 0x1D:
            _, p = u30(abc, p)
            count, p = u30(abc, p)
            for _ in range(count):
                _, p = u30(abc, p)
    return found


def languages_fix(abc):
    """Capabilities.languages[0] (только AIR) -> Capabilities.language."""
    names = multinames(abc)
    total = 0
    for i, (kind, ns, name) in names.items():
        if name != "languages":
            continue
        new = next((j for j, v in names.items() if v == (kind, ns, "language")), None)
        if new is None:
            continue
        # getproperty languages; pushbyte 0; getproperty [index]
        pattern = re.escape(b"\x66" + enc(i) + b"\x24\x00\x66") + rb"[\x80-\xff]{0,4}[\x00-\x7f]"

        def repl(m):
            code = b"\x66" + enc(new)
            return code + b"\x02" * (len(m.group(0)) - len(code)) if len(code) <= len(m.group(0)) else m.group(0)

        abc, n = re.subn(pattern, repl, abc)
        total += n
    return abc, total


version, head, tags = read_swf(OUT_SWF)
parts, total = [head], 0
for code, whole, data in tags:
    if code == 82:
        start = data.index(b"\0", 4) + 1
        abc, n = languages_fix(data[start:])
        if n:
            whole = whole[:len(whole) - len(data)] + data[:start] + abc
            total += n
    parts.append(whole)
body = b"".join(parts)
with open(OUT_SWF, "wb") as f:
    f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
print("правка languages[0]: мест", total)
