"""Full game-item data audit against captured ItemCache and community Workshop pack.
This compares actual numeric fields (not a claim that the community pack is current).
"""
import csv, json, re,collections,sys,hashlib
from pathlib import Path
import offline_catalog as c
D=Path('data'); OUT=D/'item_catalog_audit_v99'
OUT.mkdir(exist_ok=True)
original=c.original();rows,ids,admin=c.catalog();byid={r['itemID']:r for r in rows}
assert len(rows)==len(original)==25261
# Serialized materialized records equal the original in every non-ID field.
field_count=0; mismatches=[]
for oid,a in original.items():
 b=byid[ids[oid]]
 expected=dict(a,itemID=ids[oid],chainID=ids[a['chainID']],upgradeToItemID=ids[a['upgradeToItemID']] if a['upgradeToItemID']>0 else a['upgradeToItemID'])
 field_count+=len(expected)
 for k,v in expected.items():
  if b[k]!=v:mismatches.append((oid,k,v,b[k]))
assert not mismatches
equip=[r for r in rows if r['type'] in c.EQUIPMENT]
byname=collections.defaultdict(list)
for r in equip:byname[r['fullName']].append(r)
free,premium,factory=c.drop_pools(rows)
public=json.load(open(D/'items.json',encoding='utf-8-sig'))['items']
def norm(s):return re.sub(r'[^a-z0-9]','',s.lower())
lookup={norm(n):n for n in byname}
aliases={'fracturedbasaltannihilator':'fructuredbasaltannihilator','fracturedbasaltdissolver':'fructuredbasaltdissolver'}
names_to_pub={lookup.get(aliases.get(norm(x['name']),norm(x['name']))):x for x in public}
assert None not in names_to_pub and len(names_to_pub)==214
tier_names={0:'common',1:'rare',2:'epic',3:'legendary',4:'mythical',10:'divine'}
tier_letters={0:'C',1:'R',2:'E',3:'L',4:'M',10:'D'}
elem={0:'COMBINED',1:'PHYSICAL',2:'EXPLOSIVE',3:'ELECTRIC'}
typeconv={v:k for k,v in c.TYPES.items()}
simple={'weight':'weight','eneCap':'energyBase','eneReg':'energyAddon','heaCap':'heatBase','heaCol':'heatAddon','eneDmg':'damageEnergy','heaDmg':'damageHeat','eneCapDmg':'damageEnergyBase','eneRegDmg':'damageEnergyAddon','heaCapDmg':'damageHeatBase','heaColDmg':'damageHeatAddon','eneCost':'costEnergy','heaCost':'costHeat','phyRes':'resist1','expRes':'resist2','eleRes':'resist3','phyResDmg':'resist1','expResDmg':'resist2','eleResDmg':'resist3','uses':'uses','walk':'stepsPerWalk','jump':'stepsPerJump'}
def comparable(r,k):
 if k in simple:return r[simple[k]]
 if k=='health':return max(0,r['HPBase']+r['HPAddon'])
 if k=='backfire':return max(0,-(r['HPBase']+r['HPAddon']))
 if k in ('phyDmg','expDmg','eleDmg'):return [r['damageBase'],r['damageBase']+r['damageAddon']]
 if k=='range' and r['type'] in ('sideWeapon','topWeapon'):return [max(r['rangeBase']+1,1),r['rangeBase']+r['rangeAddon']]
 if k=='push':return max(0,r['push'])
 if k=='pull':return max(0,-r['push'])
 if k in ('recoil','retreat'):return max(0,r['pushSelf'])
 if k=='advance':return max(0,-r['pushSelf'])
 return None
def eq(a,b):return a==b
# Direct only; avoid treating omitted inherited values or unsupported range
# display semantics as mismatches. Output all mismatches for manual review.
field_total=0;field_same=0;meta_total=0;meta_same=0;differences=[];coverage=[]
for name,rs in sorted(byname.items()):
 pub=names_to_pub.get(name);tiers=sorted({r['specialStatus'] for r in rs});base=min(rs,key=lambda r:(r['specialStatus'],r['displayLevel']))
 pub_fields=pub_same=0;pub_meta=pub_meta_same=0
 if pub:
  for key,av,bv in [('type',typeconv[base['type']],pub['type']),('element',elem[base['damageType']],pub['element']),('transform_range',tier_letters[tiers[0]]+'-'+tier_letters[tiers[-1]],pub['transform_range'])]:
   meta_total+=1;pub_meta+=1
   if eq(av,bv):meta_same+=1;pub_meta_same+=1
   else:differences.append([name,'family',key,av,bv,'metadata'])
  for t in tiers:
   if t not in tier_names:continue
   xs=[r for r in rs if r['specialStatus']==t]
   for state,row in [(tier_names[t],min(xs,key=lambda r:r['displayLevel'])),('max_'+tier_names[t],max(xs,key=lambda r:r['displayLevel']))]:
    if state not in pub:continue
    for k,bv in pub[state].items():
     av=comparable(row,k)
     if av is None:continue
     field_total+=1;pub_fields+=1
     if eq(av,bv):field_same+=1;pub_same+=1
     else:differences.append([name,state,k,av,bv,'stat'])
 maxrows=[r for r in rs if r['itemID'] in admin];drops=[r for r in rs if r['itemID'] in set(free+premium)]
 coverage.append([name,base['type'],elem[base['damageType']],tier_letters[tiers[0]]+'-'+tier_letters[tiers[-1]],len(rs),len(maxrows),len(drops),str(base['chainID']),';'.join(str(r['itemID']) for r in maxrows),pub['name'] if pub else '',pub_fields,pub_same,pub_meta,pub_meta_same,'captured cache exact'])
for name,header,data in [('family_coverage.csv',['name','type','element','rarity_chain','level_rows','admin_variants','drop_variants','chain_id','admin_ids','community_name','community_stats_compared','community_stats_equal','community_metadata_compared','community_metadata_equal','cache_status'],coverage),('community_differences.csv',['name','stage','field','original_cache','community_pack','class'],differences)]:
 with open(OUT/name,'w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(data)
result={'original_active_records':len(original),'exact_fields':field_count,'non_id_changes':0,'equipment_family_count':len(byname),'admin_variants':len(admin),'all_equipment_families_in_admin':all(x[5]>0 for x in coverage),'drop_variants':len(set(free+premium)),
 'families_in_community_pack':len(names_to_pub),'families_without_community_ref':len(byname)-len(names_to_pub),'community_direct_stat_fields_compared':field_total,'community_direct_stat_fields_matching':field_same,'community_metadata_compared':meta_total,'community_metadata_matching':meta_same,'community_differences_by_field':dict(collections.Counter(d[2] for d in differences)),
 'other_non_equipment_active':dict(collections.Counter(r['type'] for r in rows if r['type'] not in c.EQUIPMENT)), 'method':'Original captured active ItemCache vs materialized code: exact serialized fields with intentional ID remapping; community pack comparison only explicitly supplied comparable stats, not an authority over original.'}
(OUT/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
