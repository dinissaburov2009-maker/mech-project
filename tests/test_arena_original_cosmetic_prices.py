"""Cross-check local paint choices against original captured ItemCache and native symbols.
Prices are cached historical values, not live official offers or observed bot purchase odds.
"""
import json,re,sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path("scripts").resolve()))
import offline_catalog as c
raw=zlib.decompress(c.SOURCE.read_bytes())
records=c.decode(raw)
assert len(records)==36269 and c.encode(records)==raw
all_kits=[r for r in records if r["type"]=="kit" and r["subType"]=="color"]
assert len(all_kits)==22
in_shop={int(r["animation"]):r["costTokens"] for r in all_kits if r["isInShop"]}
expected={0:0,1:7,3:5,4:7,5:5,7:5,8:20,9:100,500:50,501:50,502:50,510:100,511:100,520:200,521:200,522:200,530:300,531:300}
assert in_shop==expected
assert {int(r["animation"]) for r in all_kits if not r["isInShop"]}=={2,6,540,541}
assert all(r["isDeprecated"] for r in all_kits) # legacy markers, explicitly not live availability
assert next(r for r in all_kits if r["animation"]=="0")["costGold"]==300
s=Path("scripts/LocalArenaBots.as").read_text()
palette=lambda n:json.loads(re.search(n+r":Array=(\[[^;]+\])",s)[1])
selected=sum((palette(n) for n in ("BASIC","MID","VALUABLE","ELITE")),[])
assert len(selected)==len(set(selected))==17 and set(selected)==set(expected)-{0}
assert sorted(palette("PAINT"))==sorted(x for x in selected if x<500)
native=Path("extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as").read_text()
colors={int(i) for i in re.findall(r"colorsDB\[(\d+)\] =",native)}
assert set(palette("PAINT"))<=colors and not set(range(11,22))&set(selected)
assert "PATTERN_COLORS_FIRST_ID:uint = 500" in native
assert 'externalAssetsM.getAsset("general","ColorPattern" + param2)' in native
assert "return this.getItemColorByLevel(_loc2_.specialStatus,_loc2_.displayLevel,_loc2_.type);" in native
assert "if(param1 == ItemRarityResolver.RARITY_ASCENDED)" in native
assets=json.loads(Path("extracted/catalog_preview.json").read_text())["generalLibraryExt"]
symbols=assets["scripts/com/supermechs/generalLibrary"]
assert all("ColorPattern"+str(x)+".as" in symbols for x in selected if x>=500)
assert all(any("ColorPattern"+str(x) in k for k in assets) for x in selected if x>=500)
print("PASS: exact 18 cached shop records including removal, 17 authentic paid cosmetics, 10 original extension pattern symbols; unavailable and native-power-only IDs excluded.")
