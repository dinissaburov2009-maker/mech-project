#!/usr/bin/env python3
"""Мастерская, только туториал: коснулся детали в инвентаре -> она сразу надета.
Запускать после patch_code.py. В конец BMScreenWorkshop.dragItem добавляет:
if (param1 == DRAG_TYPE_INVENTORY && tutorialM.isTutorialActive()) {
    dropItemAtClosestEquipment(); stopDraggingItem();
}"""
import struct, zlib

# функции разбора берём из patch_code.py, не запуская сами правки
src = open("scripts/patch_code.py", encoding="utf-8").read()
exec(src.split("version, head, tags = read_swf(OUT_SWF)")[0])


def tap_fix(abc):
    names, classes, bodies = parse(abc)
    traits = classes.get("BMScreenWorkshop")
    if not traits or "dragItem" not in traits:
        return abc, 0
    code_of_class = b"".join(abc[bodies[m][0]:bodies[m][1]] for _, m in traits.values() if m in bodies)

    def find(name):
        best = (0, None)
        for i, (_, _, value) in names.items():
            if value == name:
                used = sum(code_of_class.count(op + enc(i)) for op in (b"\x60", b"\x66", b"\x46", b"\x4f"))
                best = max(best, (used, i), key=lambda t: t[0])
        if best[1] is None:
            raise KeyError(name)
        return best[1]

    this = b"\xd0"                                   # getlocal0
    try:
        checks = [
            # param1 != DRAG_TYPE_INVENTORY -> пропустить (ifne)
            (b"\xd1" + this + b"\x66" + enc(find("DRAG_TYPE_INVENTORY")), 0x14),
            # !tutorialM.isTutorialActive() -> пропустить (iffalse)
            (this + b"\x66" + enc(find("tutorialM"))
             + b"\x46" + enc(find("isTutorialActive")) + b"\x00", 0x12),
        ]
        block = (this + b"\x4f" + enc(find("dropItemAtClosestEquipment")) + b"\x00"
                 + this + b"\x4f" + enc(find("stopDraggingItem")) + b"\x00")
    except KeyError as e:
        print("касание: не нашлось имя", e)
        return abc, 0

    for test, jump in reversed(checks):
        block = test + bytes([jump]) + len(block).to_bytes(3, "little") + block

    start, end, _ = bodies[traits["dragItem"][1]]
    r = Reader(abc, start)
    head = r.many(4)
    length = r.u()
    old = abc[r.p:r.p + length]
    rest = abc[r.p + length:end]
    if rest != b"\x00" or old[-1:] != b"\x47":
        print("касание: метод устроен не так, как ожидалось, не трогаю")
        return abc, 0
    code = old[:-1] + block + b"\x47"
    head[0] = max(head[0], 4)
    body = b"".join(enc(v) for v in head) + enc(len(code)) + code + rest
    return abc[:start] + body + abc[end:], 1


version, head, tags = read_swf(OUT_SWF)
parts, total = [head], 0
for code, whole, data in tags:
    if code == 82:
        start = data.index(b"\0", 4) + 1
        abc, n = tap_fix(data[start:])
        if n:
            data = data[:start] + abc
            whole = struct.pack("<HI", (82 << 6) | 63, len(data)) + data
            total += n
    parts.append(whole)
body = b"".join(parts)
with open(OUT_SWF, "wb") as f:
    f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
print("правка надевания по касанию:", total)
