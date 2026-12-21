#!/usr/bin/env python3
"""Мастерская: слоты корпуса, ног и дрона не считаются закрытыми по уровню.
В начало BMScreenWorkshop.isEquipmentLocked(id, type) добавляет:
if (type == "torso" || type == "drone" || type == "leg") return false;
Запускать после patch_code.py."""
import struct, zlib

# parse из patch_code.py и string_ids из patch_trace.py, без запуска самих правок
src = open("scripts/patch_code.py", encoding="utf-8").read()
exec(src.split("version, head, tags = read_swf(OUT_SWF)")[0])
trace_src = open("scripts/patch_trace.py", encoding="utf-8").read()
exec("def string_ids" + trace_src.split("def string_ids")[1].split("def trace_fix")[0])


def unlock_fix(abc):
    names, classes, bodies = parse(abc)
    traits = classes.get("BMScreenWorkshop")
    strings = string_ids(abc)
    if not traits or "isEquipmentLocked" not in traits or any(s not in strings for s in ("torso", "drone", "leg")):
        return abc, 0
    start, end, _ = bodies[traits["isEquipmentLocked"][1]]
    r = Reader(abc, start)
    head = r.many(4)
    length = r.u()
    old = abc[r.p:r.p + length]
    rest = abc[r.p + length:end]
    if rest != b"\x00":
        return abc, 0

    ret_false = b"\x27\x48"                          # pushfalse; returnvalue
    # type != "leg" -> перепрыгнуть return false (ifne)
    checks = b"\xd2\x2c" + enc(strings["leg"]) + b"\x14" + len(ret_false).to_bytes(3, "little")
    # type == "drone" / "torso" -> сразу на return false (ifeq)
    for s in ("drone", "torso"):
        checks = b"\xd2\x2c" + enc(strings[s]) + b"\x13" + len(checks).to_bytes(3, "little") + checks
    code = checks + ret_false + old
    head[0] = max(head[0], 2)
    body = b"".join(enc(v) for v in head) + enc(len(code)) + code + rest
    return abc[:start] + body + abc[end:], 1


version, head, tags = read_swf(OUT_SWF)
parts, total = [head], 0
for code, whole, data in tags:
    if code == 82:
        start = data.index(b"\0", 4) + 1
        abc, n = unlock_fix(data[start:])
        if n:
            data = data[:start] + abc
            whole = struct.pack("<HI", (82 << 6) | 63, len(data)) + data
            total += n
    parts.append(whole)
body = b"".join(parts)
with open(OUT_SWF, "wb") as f:
    f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
print("правка замка слотов корпуса, ног и дрона:", total)
