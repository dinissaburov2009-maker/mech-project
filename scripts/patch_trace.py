#!/usr/bin/env python3
"""Временные метки для поиска бага мастерской: каждый метод из METHODS при входе
делает trace("имяМетода"). Запускать после patch_code.py и patch_tap.py."""
import struct, zlib

src = open("scripts/patch_code.py", encoding="utf-8").read()
exec(src.split("version, head, tags = read_swf(OUT_SWF)")[0])

METHODS = ["onInventoryItemDown", "dragItem", "dropItemAtClosestEquipment", "equipItem",
           "refreshAfterEquip", "onInventoryItemUp", "onSlotUp", "onMechItemHitAreaUp",
           "onDragItemHitAreaUp", "onDragMouseLeave", "stopDraggingItem"]


def string_ids(abc):
    """{строка: номер в пуле констант}"""
    r = Reader(abc, 4)
    for _ in range(2):
        r.many(max(r.u() - 1, 0))
    doubles = max(r.u() - 1, 0)
    r.p += 8 * doubles
    out = {}
    for i in range(1, r.u()):
        size = r.u()
        out[abc[r.p:r.p + size].decode("utf-8", "replace")] = i
        r.p += size
    return out


def trace_fix(abc):
    names, classes, bodies = parse(abc)
    traits = classes.get("BMScreenWorkshop")
    if not traits:
        return abc, []
    found = [i for i, v in names.items() if v[2] == "trace" and v[0] == 7]
    if not found:
        print("метки: не нашлось имя trace")
        return abc, []
    trace = max(found, key=lambda i: abc.count(b"\x4f" + enc(i)))
    strings = string_ids(abc)
    edits, done = [], []
    for name in METHODS:
        if name not in traits or name not in strings:
            continue
        start, end, _ = bodies[traits[name][1]]
        r = Reader(abc, start)
        head = r.many(4)
        length = r.u()
        old = abc[r.p:r.p + length]
        rest = abc[r.p + length:end]
        if rest != b"\x00":
            continue
        # findpropstrict trace; pushstring имя; callpropvoid trace(1)
        code = b"\x5d" + enc(trace) + b"\x2c" + enc(strings[name]) + b"\x4f" + enc(trace) + b"\x01" + old
        head[0] = max(head[0], 4)
        edits.append((start, end, b"".join(enc(v) for v in head) + enc(len(code)) + code + rest))
        done.append(name)
    for start, end, body in sorted(edits, reverse=True):  # с конца, чтобы позиции не съезжали
        abc = abc[:start] + body + abc[end:]
    return abc, done


version, head, tags = read_swf(OUT_SWF)
parts, total = [head], []
for code, whole, data in tags:
    if code == 82:
        start = data.index(b"\0", 4) + 1
        abc, done = trace_fix(data[start:])
        if done:
            data = data[:start] + abc
            whole = struct.pack("<HI", (82 << 6) | 63, len(data)) + data
            total += done
    parts.append(whole)
body = b"".join(parts)
with open(OUT_SWF, "wb") as f:
    f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
print("метки мастерской:", len(total), total)
