"""Turn manually verified screenshot observations into ADMIN build-template JSON.
This does not recognize images itself. Supply explicit source observations;
unknown or ambiguous slots remain drafts rather than guessed items/levels/paint.
Run from repo root: python scripts/build_photo_import.py observations.json > build.json
Input {name, observations:[{slot,name,rarity,level,power,color} OR {slot,note}]}.
Numeric rarity uses native 0,1,2,3,4,10. `level` may be "MAX" if confirmed.
"""
import json,sys
from pathlib import Path
import offline_catalog as c
SLOTS={'torso','leg','drone','teleport','charge','harpoon','perk','shield'}|{f'sideWeapon{i}' for i in range(1,5)}|{f'topWeapon{i}' for i in range(1,3)}|{f'module{i}' for i in range(1,9)}
RARITY={'common':0,'rare':1,'epic':2,'legendary':3,'mythical':4,'divine':10}
COLORS=set(range(1,10))|set(range(11,22))|{0,100,101,102,103,301,302,303,500,501,502,510,511,520,521,522,530,531,540,541}|set(range(201,219))

def convert(doc,rows=None):
 if rows is None:rows=c.catalog()[0]
 name=doc['name']; assert isinstance(name,str) and 1<=len(name)<=24 and not any(ord(ch)<32 or ch in '<>' for ch in name)
 clean={'format':'MECH-BUILD-1','name':name,'parts':[],'unknown':[]};seen=set()
 for obs in doc['observations']:
  slot=obs['slot']; assert slot in SLOTS and slot not in seen;seen.add(slot)
  typ=slot.rstrip('0123456789');note=obs.get('note')
  if not note:
   rarity=obs.get('rarity');rarity=RARITY.get(rarity.lower(),None) if isinstance(rarity,str) else rarity
   matches=[r for r in rows if r['type']==typ and r['fullName'].casefold()==str(obs.get('name','')).casefold() and r['specialStatus']==rarity]
   level=obs.get('level')
   if level=='MAX' and matches:level=max(r['displayLevel'] for r in matches)
   matches=[r for r in matches if r['displayLevel']==level]
   if len(matches)!=1:note='Item/rarity/level missing or ambiguous: '+str(obs.get('name','?'))[:65]
   else:
    d=matches[0];color=obs.get('color');power=obs.get('power')
    if type(color) is not int or color not in COLORS or type(power) is not int or not d['minPowerToHave']<=power<=max(d['minPowerToHave'],d['powerToUpgrade']):note=f'Confirm Power and paint for ID {d["itemID"]} (Lv {d["displayLevel"]})'
    else:clean['parts'].append(dict(slot=slot,item=d['itemID'],power=power,color=color,level=d['displayLevel'],rarity=d['specialStatus']))
  if note:clean['unknown'].append(dict(slot=slot,note=str(note)[:120].replace('<','').replace('>','').replace('\n',' ')))
 assert clean['parts'] or clean['unknown']
 return clean
if __name__=='__main__':
 print(json.dumps(convert(json.loads(Path(sys.argv[1]).read_text())),ensure_ascii=False,indent=2))
