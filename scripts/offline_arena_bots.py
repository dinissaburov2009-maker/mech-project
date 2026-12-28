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
    if not legal_equipment(parts,db):return None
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

def role_code(typ,idx):
    return {"torso":1,"leg":2,"sideWeapon":10,"topWeapon":20,"drone":30,"module":40,"teleport":60,"charge":61,"harpoon":62}[typ]+idx

def resistance_mask(row):
    return tuple(i for i in (1,2,3) if row["resist"+str(i)]>0)

def jump_weapon(row):
    return row["pushSelf"]!=0 and "shotgun" not in row["animation"]

def legal_equipment(parts,db):
    resist=set();jump=True;fire=False
    for ident,typ,idx in parts:
        row=db[ident]
        if typ=="module":
            mask=set(resistance_mask(row))
            if resist&mask:return False
            resist.update(mask)
        if typ=="leg":jump=row["stepsPerJump"]>0
        if jump_weapon(row):fire=True
    return jump or not fire

def alternative_score(base,other):
    typ=base["type"]
    if other["type"]!=typ or other["itemID"]==base["itemID"]:return None
    if other["weight"]>base["weight"]+({"torso":45,"leg":30,"module":12}.get(typ,22)):return None
    def d(k,floor=1):return abs(base[k]-other[k])/max(abs(base[k]),abs(other[k]),floor)
    weight=d("weight",20)
    if typ in ("sideWeapon","topWeapon","drone"):
        if other["damageType"]!=base["damageType"] or jump_weapon(other)!=jump_weapon(base):return None
        if abs(other["rangeBase"]-base["rangeBase"])>2 or abs((other["rangeBase"]+other["rangeAddon"])-(base["rangeBase"]+base["rangeAddon"]))>3:return None
        if other["damageBase"]+other["damageAddon"]<.65*(base["damageBase"]+base["damageAddon"]):return None
        if other["costHeat"]>base["costHeat"]+45 or other["costEnergy"]>base["costEnergy"]+45:return None
        if other["uses"]>0 and (base["uses"]==0 or other["uses"]<max(1,base["uses"]//2)):return None
        return 2*weight+2*d("rangeBase",2)+1.4*d("rangeAddon",2)+d("damageBase",50)+d("damageAddon",50)+d("costEnergy",25)+d("costHeat",25)+d("damageHeat",25)+d("damageEnergy",25)+.6*d("push",1)
    if typ in ("torso","leg"):
        if other["damageType"]!=base["damageType"] or other["HPBase"]<.72*base["HPBase"]:return None
        if typ=="leg" and (other["stepsPerJump"]>0)!=(base["stepsPerJump"]>0):return None
        return 2*weight+2*d("HPBase",100)+d("energyBase",25)+d("energyAddon",20)+d("heatBase",25)+d("heatAddon",20)+d("stepsPerWalk",1)+d("stepsPerJump",1)
    if typ=="module":
        if other["subType"]!=base["subType"] or resistance_mask(other)!=resistance_mask(base):return None
        if base["HPBase"] and other["HPBase"]<.70*base["HPBase"]:return None
        # Avoid swapping a battery into a heat-only engine or vice versa.
        for k in ("energyBase","heatBase","energyAddon","heatAddon"):
            if base[k]>0 and other[k]<.45*base[k]:return None
        return weight+2*d("HPBase",40)+d("energyBase",20)+d("energyAddon",15)+d("heatBase",20)+d("heatAddon",15)
    return None

@lru_cache(maxsize=1)
def variants():
    db,_=records();ends=[r for r in db.values() if r["specialStatus"]==10 and r["upgradeToItemID"]==-1]
    result=[]
    for _,damage,recipe in ARCHETYPES:
        roster=[]
        for role,threshold,*primary in recipe:
            typ,idx=slot(role);base=db[primary[0]]
            candidates=[]
            for other in ends:
                n=alternative_score(base,other)
                if n is not None:candidates.append((n,other["itemID"]))
            candidates.sort()
            ids=[i for _,i in candidates[:6]]
            # Exact chains, not custom stats or mixed rarity IDs.
            if ids:roster.append([role_code(typ,idx),[chain(i) for i in ids]])
        result.append(roster)
    return result

def generate():
    data=profiles()
    print("Arena bot archetypes:",[(a[0],len(p),p[0][0],p[-1][0],p[-1][2]) for a,p in zip(ARCHETYPES,data)])
    # Keep individual constants small and runtime decoding per archetype.
    literals=",\n".join(json.dumps(json.dumps(p,separators=(",",":"))) for p in data)
    alternatives=variants()
    packed=",\n".join(json.dumps(json.dumps(p,separators=(",",":"))) for p in alternatives)
    assert all(len(json.dumps(p,separators=(",",":")))<60000 for p in alternatives)
    # Top ranks use whole coherent meta-inspired loadouts; each family/style
    # list has budget-compatible variants of exactly the same weapon core.
    from offline_arena_meta import meta_profiles
    meta=meta_profiles()
    m='['+','.join('['+','.join(json.dumps(json.dumps(f,separators=(",",":"))) for f in g)+']' for g in meta)+']'
    assert all(len(json.dumps(f,separators=(",",":")))<60000 for g in meta for f in g)
    return 'package { public class LocalArenaBotData { private static const ROWS:Array=['+literals+']; private static const VARIANTS:Array=['+packed+']; private static const META:Array='+m+'; public static function getProfiles(id:int):Array{return JSON.parse(ROWS[id]) as Array;} public static function getVariants(id:int):Array{return JSON.parse(VARIANTS[id]) as Array;} public static function getMetaCount(group:int):int{return META[group].length;} public static function getMetaProfiles(group:int,id:int):Array{return JSON.parse(META[group][id]) as Array;} } }'
if __name__=="__main__":generate()
