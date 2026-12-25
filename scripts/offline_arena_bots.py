"""Authored OFFLINE bot archetypes using only exact original active item rows.

The original server's ranked player rosters were not captured. The following
six different themed compositions are local estimates, not official builds.
Each item progression is the actual native upgradeToItemID chain. Computed
budget follows BMPlayerData.getMechStructurePowerRatingPrecise (drone twice).
"""
import json, math, re
from functools import lru_cache
from offline_catalog import catalog

PR_OFFSETS={0:0,1:10,2:30,3:60,4:100,10:150}
# Role = (native slot, minimum individual PR before optional equipment,
# prioritized terminal original offline IDs, in matching damage element).
# The low alternatives have genuinely lower native tiers, not fake rarity.
ARCHETYPES=[
 ("Physical Fortress",1,[
    ("torso",1,40045,40013),("leg",1,41557,40061),("sideWeapon1",1,40117,16960),
    ("sideWeapon2",8,40157,19140),("topWeapon1",10,40237,19590,19150),
    ("topWeapon2",31,40277,19150),("sideWeapon3",61,40125,16540),
    ("drone",15,41317,13540),("module1",10,40821,12410),("module2",15,41245,11960),
    ("module3",25,41245,11960),("module4",40,40365,40370),
    ("module5",61,41525,12590),("module6",81,41541,12710)
 ]),
 ("Physical Skirmisher",1,[
    ("torso",1,40037,40013),("leg",1,40077,40061),("sideWeapon1",1,40189,15490),
    ("sideWeapon2",8,40173,16960),("topWeapon1",10,40245,19150),
    ("topWeapon2",31,40261,19590),("sideWeapon3",61,40221,19140),
    ("drone",15,40333,13540),("module1",10,41245,11960),("module2",15,40821,12410),
    ("module3",30,40365,40370),("module4",40,40365,40370),
    ("module5",61,41581,12140),("module6",81,41541,12710)
 ]),
 ("Heat Overheater",2,[
    ("torso",1,40429,40413),("leg",1,41565,40477),("sideWeapon1",1,40629,17140),
    ("sideWeapon2",8,40589,15640),("topWeapon1",10,40677,19180),
    ("topWeapon2",31,40733,20030),("sideWeapon3",61,40597,16240),
    ("drone",15,40765,13690),("module1",10,40821,12410),("module2",15,40821,12410),
    ("module3",25,40829,12710),("module4",40,41245,11960),
    ("module5",61,40837,12590),("module6",81,41581,12140),("module7",101,40365,40370)
 ]),
 ("Heat Pressure",2,[
    ("torso",1,40445,40413),("leg",1,40485,40477),("sideWeapon1",1,40557,16690),
    ("sideWeapon2",8,40637,17140),("topWeapon1",10,40685,19180),
    ("topWeapon2",31,40741,20030),("sideWeapon3",61,40565,16240),
    ("drone",15,40789,13690),("module1",10,40821,12410),("module2",15,41245,11960),
    ("module3",30,41517,12590),("module4",40,41581,12140),
    ("module5",61,41541,12710),("module6",81,40365,40370)
 ]),
 ("Energy Drainer",3,[
    ("torso",1,40869,40861),("leg",1,41573,40893),("sideWeapon1",1,41069,17290),
    ("sideWeapon2",8,41029,15790),("topWeapon1",11,41101,20170),
    ("topWeapon2",31,41141,20170),("sideWeapon3",61,41037,16390),
    ("drone",15,41173,13840),("module1",10,41245,11960),("module2",15,41245,11960),
    ("module3",25,41253,12260),("module4",40,40821,12410),
    ("module5",61,41261,12140),("module6",81,41541,12710),("module7",101,40365,40370)
 ]),
 ("Energy Range",3,[
    ("torso",1,40885,40861),("leg",1,40893),("sideWeapon1",1,41013,16840),
    ("sideWeapon2",8,41021,17290),("topWeapon1",11,41125,20170),
    ("topWeapon2",31,41093,20170),("sideWeapon3",61,41077,15790),
    ("drone",15,41165,13840),("module1",10,41245,11960),("module2",15,41245,11960),
    ("module3",30,41581,12140),("module4",40,40821,12410),
    ("module5",61,40365,40370),("module6",81,41541,12710)
 ])
]
def power(row):return PR_OFFSETS[row["specialStatus"]]+row["displayLevel"]
def slot(s):
    m=re.fullmatch(r'(.*?)(\d+)',s)
    return (m.group(1),int(m.group(2))) if m else (s,0)
@lru_cache(maxsize=1)
def records():
    rows,_,_=catalog()
    db={r["itemID"]:r for r in rows}
    previous={}
    for r in rows:
        nxt=r["upgradeToItemID"]
        if nxt>0:
            assert nxt in db
            assert nxt not in previous
            previous[nxt]=r["itemID"]
    return db,previous
@lru_cache(maxsize=None)
def chain(end):
    db,prev=records(); ids=[end]
    while ids[-1] in prev:
        before=prev[ids[-1]]
        assert before not in ids and db[before]["type"]==db[end]["type"]
        ids.append(before)
    ids.reverse()
    assert all(power(db[a])<power(db[b]) and db[a]["upgradeToItemID"]==b for a,b in zip(ids,ids[1:]))
    return ids
def best(ends,level):
    db,_=records()
    for end in ends:
        choices=[i for i in chain(end) if power(db[i])<=level]
        if choices:return choices[-1]
    return None
def review(parts,damage):
    db,_=records(); seen=set(); weight=score=peak=0; base={k:0 for k in ("HPBase","energyBase","energyAddon","heatBase","heatAddon")}; weapons=[]
    for item,typ,idx in parts:
        r=db[item]
        assert not r["isDeprecated"] and r["type"]==typ and (typ,idx) not in seen and r["weight"]>=0
        seen.add((typ,idx));weight+=r["weight"];score+=power(r)*r["weight"]*(2 if typ=="drone" else 1);peak=max(peak,power(r))
        if typ in ("torso","leg","module"):
            for k in base:base[k]+=r[k]
        elif typ in ("sideWeapon","topWeapon","drone"):
            assert r["damageType"]==damage
            weapons.append(r)
    if not {("torso",0),("leg",0),("sideWeapon",1)}<=seen or not weapons or weight>1000 or base["HPBase"]<=0:return None
    if any(w["costEnergy"]>base["energyBase"] or w["costHeat"]>base["heatBase"] for w in weapons):return None
    # Native turns allow two attacks. The selected storage/regeneration/cooling
    # must sustain a pair of the highest-cost attacks (or the native cooldown).
    if max(w["costEnergy"] for w in weapons)*2>base["energyBase"]+base["energyAddon"]:return None
    if max(w["costHeat"] for w in weapons)*2>base["heatBase"]+base["heatAddon"]:return None
    return [math.ceil(score/1000),peak,weight,parts]
@lru_cache(maxsize=1)
def profiles():
    db,_=records();result=[]
    for name,damage,recipe in ARCHETYPES:
        built=[];seen=set()
        for level in range(1,152):
            parts=[];weight=0
            for role,threshold,*ends in recipe:
                typ,idx=slot(role)
                assert all(db[i]["type"]==typ for i in ends)
                if level<threshold:continue
                item=best(tuple(ends),level)
                if item is None:continue
                if weight+db[item]["weight"]>1000:continue
                weight+=db[item]["weight"];parts.append([item,typ,idx])
            reviewed=review(parts,damage)
            key=tuple(tuple(p) for p in parts)
            if reviewed and key not in seen:built.append(reviewed);seen.add(key)
        built.sort(key=lambda r:(r[0],r[1],len(r[3])))
        assert built and built[0][0]<=2 and built[-1][0]>=120,(name,built[0],built[-1])
        result.append(built)
    return result
def generate():
    data=profiles()
    print("Arena bot archetypes:",[(a[0],len(p),p[0][0],p[-1][0],p[-1][2]) for a,p in zip(ARCHETYPES,data)])
    # Keep individual constants small and runtime decoding per archetype.
    literals=",\n".join(json.dumps(json.dumps(p,separators=(",",":"))) for p in data)
    return 'package { public class LocalArenaBotData { private static const ROWS:Array=['+literals+']; public static function getProfiles(id:int):Array{return JSON.parse(ROWS[id]) as Array;} } }'
if __name__=="__main__":generate()
