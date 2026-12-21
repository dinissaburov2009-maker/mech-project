#!/usr/bin/env python3
"""Правки байткода в out/patched.swf:
1) Capabilities.languages[0] (только AIR) -> Capabilities.language
2) BMLoginManager.doLogIn: без сервера, через 2 с обычная ветка игры "вход не удался"
   -> экран "новый / существующий игрок".
3) cacheAsBitmapMatrix (только AIR, в Ruffle нет) -> чтение и запись убраны."""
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


class Reader:
    def __init__(self, data, p=0):
        self.d, self.p = data, p

    def u(self):
        v, self.p = u30(self.d, self.p)
        return v

    def byte(self):
        self.p += 1
        return self.d[self.p - 1]

    def many(self, n):
        return [self.u() for _ in range(n)]

    def traits(self):
        out = []
        for _ in range(self.u()):
            name, kind = self.u(), self.byte()
            low = kind & 15
            if low in (0, 6):
                self.many(2)
                if self.u():
                    self.byte()
            else:
                _, index = self.u(), self.u()
                if low in (1, 2, 3):
                    out.append((name, index))
            if kind & 0x40:
                self.many(self.u())
        return out


def parse(abc):
    """multinames {номер: (вид, ns, имя)}, методы классов и тела методов."""
    r = Reader(abc, 4)
    for _ in range(2):
        r.many(max(r.u() - 1, 0))
    # отдельной строкой: в "r.p += ... r.u()" Python берёт r.p до чтения числа
    doubles = max(r.u() - 1, 0)
    r.p += 8 * doubles
    strings = [""]
    for _ in range(max(r.u() - 1, 0)):
        size = r.u()
        strings.append(abc[r.p:r.p + size].decode("utf-8", "replace"))
        r.p += size
    for _ in range(max(r.u() - 1, 0)):
        r.byte()
        r.u()
    for _ in range(max(r.u() - 1, 0)):
        r.many(r.u())
    names = {}
    for i in range(1, r.u()):
        kind = r.byte()
        if kind in (0x07, 0x0D):
            ns, x = r.u(), r.u()
            names[i] = (kind, ns, strings[x])
        elif kind in (0x09, 0x0E):
            x, s = r.u(), r.u()
            names[i] = (kind, s, strings[x])
        elif kind in (0x0F, 0x10, 0x1B, 0x1C):
            r.u()
        elif kind == 0x1D:
            r.u()
            r.many(r.u())
    for _ in range(r.u()):  # method_info
        count = r.u()
        r.u()
        r.many(count)
        r.u()
        flags = r.byte()
        if flags & 0x08:
            for _ in range(r.u()):
                r.u()
                r.byte()
        if flags & 0x80:
            r.many(count)
    for _ in range(r.u()):  # metadata
        r.u()
        r.many(2 * r.u())
    classes = {}
    count = r.u()
    for _ in range(count):
        name = r.u()
        r.u()
        if r.byte() & 0x08:
            r.u()
        r.many(r.u())
        r.u()
        traits = r.traits()
        classes[names.get(name, (0, 0, ""))[2]] = {names[n][2]: (n, m) for n, m in traits}
    for _ in range(count):
        r.u()
        r.traits()
    for _ in range(r.u()):
        r.u()
        r.traits()
    bodies = {}
    for _ in range(r.u()):
        method = r.u()
        start = r.p
        head = r.many(4)  # max_stack, local_count, init_scope, max_scope
        length = r.u()
        r.p += length
        for _ in range(r.u()):
            r.many(5)
        end = r.p
        r.traits()
        bodies[method] = (start, end, head)
    return names, classes, bodies


def languages_fix(abc, names):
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


def air_props_fix(abc):
    """Свойства, которых нет в Ruffle. Длина кода не меняется, лишнее забивается nop."""
    names, _, bodies = parse(abc)
    data, total = bytearray(abc), 0
    for i, (kind, _, name) in names.items():
        if name != "cacheAsBitmapMatrix" or kind not in (7, 9):
            continue
        # setproperty/initproperty -> pop, pop; getproperty -> pop, pushnull
        for op, new in ((b"\x61", b"\x29\x29"), (b"\x68", b"\x29\x29"), (b"\x66", b"\x29\x20")):
            old = op + enc(i)
            new += b"\x02" * (len(old) - 2)
            for start, end, _head in bodies.values():
                p = data.find(old, start, end)
                while p >= 0:
                    data[p:p + len(old)] = new
                    total += 1
                    p = data.find(old, p + len(old), end)
    return bytes(data), total


def login_fix(abc):
    names, classes, bodies = parse(abc)
    cls_traits = classes.get("BMLoginManager")
    if not cls_traits:
        return abc, 0

    def find(name):
        found = sorted((v[0], i) for i, v in names.items() if v[2] == name and v[0] in (7, 9))
        return found[0][1]

    start, end, head = bodies[cls_traits["doLogIn"][1]]
    failed = cls_traits["onExternalSignInFailed"][0]
    code = (b"\xd0\x30"                              # getlocal0; pushscope
            + b"\x60" + enc(find("TweenMax"))        # getlex TweenMax
            + b"\x24\x02"                            # pushbyte 2 (секунды)
            + b"\xd0\x66" + enc(failed)              # this.onExternalSignInFailed
            + b"\x20\x56\x01"                        # [null]
            + b"\x4f" + enc(find("delayedCall")) + b"\x03"
            + b"\x47")                               # returnvoid
    head[0] = max(head[0], 8)
    body = b"".join(enc(v) for v in head) + enc(len(code)) + code + enc(0)
    return abc[:start] + body + abc[end:], 1


version, head, tags = read_swf(OUT_SWF)
parts, lang, login, air = [head], 0, 0, 0
for code, whole, data in tags:
    if code == 82:
        start = data.index(b"\0", 4) + 1
        abc = data[start:]
        abc, a = languages_fix(abc, parse(abc)[0])
        abc, c = air_props_fix(abc)
        abc, b = login_fix(abc)
        if a or b or c:
            data = data[:start] + abc
            whole = struct.pack("<HI", (82 << 6) | 63, len(data)) + data
            lang, login, air = lang + a, login + b, air + c
    parts.append(whole)
body = b"".join(parts)
with open(OUT_SWF, "wb") as f:
    f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
print("правка languages[0]: мест", lang)
print("правка doLogIn (вход без сервера):", login)
print("правка cacheAsBitmapMatrix: мест", air)
