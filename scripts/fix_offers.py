"""BMOneTimeSpecialOffersManager без сервера.

Список предложений приходит только с сервера (parseData), поэтому getOfferByID
падает (#1009) после боя на карте мира и может упасть в мастерской.
isDisplayingOffersAllowed() теперь всегда false: это закрывает оба входа.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game


def patch(abc):
    names, classes, bodies = game.parse(abc)
    start, end, header = bodies[classes['BMOneTimeSpecialOffersManager']['isDisplayingOffersAllowed'][1]]
    reader = game.Reader(abc, start)
    reader.many(4)
    length = reader.u()
    code = abc[reader.p:reader.p+length]
    rest = abc[reader.p+length:end]
    if code[:2] != b'\xd0\x30' or rest[0] != 0:
        raise ValueError("Неожиданный isDisplayingOffersAllowed")
    new = b'\xd0\x30\x27\x48'  # getlocal0, pushscope, pushfalse, returnvalue
    body = b''.join(map(game.enc, header)) + game.enc(len(new)) + new + rest
    abc = abc[:start] + body + abc[end:]
    game.parse(abc)
    return abc


path = Path(game.OUT_SWF)
version, head, tags = game.read_swf(str(path))
parts, count = [head], 0
for tag, whole, data in tags:
    if tag == 82:
        at = data.index(b'\0', 4) + 1
        if game.D in game.parse(data[at:])[1]:
            data = data[:at] + patch(data[at:])
            whole = game.struct.pack('<HI', (82 << 6) | 63, len(data)) + data
            count += 1
    parts.append(whole)
if count != 1:
    sys.exit("Expected one game ABC")
body = b''.join(parts)
path.write_bytes(b'CWS' + bytes([version]) + game.struct.pack('<I', len(body) + 8)
                 + game.zlib.compress(body, 9))
print("правка спецпредложений без сервера:", count)
