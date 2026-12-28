"""Detached Round1 Tier2/3 public-video-derived candidate plans, never live data.

Uses native catalog and D52's existing review gate contract. Only observed HUD
fields are asserted as exact. Repeat group identities, unobserved resistances,
parts/weapon choices, native theme/code and multiplier are hypotheses.
"""
from __future__ import annotations
import argparse,json,math,re
from pathlib import Path
from raid_native_candidate_review import load_native,key_for,check,load_json
from offline_vehicles import power_rating

ROOT=Path(__file__).resolve().parents[1]
# (role, native tile hypothesis, base torso/leg, modules, combat slot candidates)
# Keep early difficulty matched with modest, same-family weapons; no hidden
# item/weapon identities claimed. No per-stat synthetic overrides.
SPECS={
 'R1-T2-1':{'theme':2,'themeEvidence':'forest visual; native FOREST candidate','scale':1.5,'roles':[
  ('TK','T2',24727,24127,[],{'sideWeapon1':15587,'topWeapon1':19157}),
  ('ME','M2',21837,11077,[12387],{'sideWeapon1':15587,'sideWeapon2':16187,'topWeapon1':19157}),
  ('BS','B3',22831,10462,[11792,12091,12092,12391,12392],{'sideWeapon1':15741,'sideWeapon2':18941,'topWeapon1':20121,'drone':14241})]},
 'R1-T3-1':{'theme':3,'themeEvidence':'blue futuristic visual; native SEA candidate, not established','scale':1.5,'roles':[
  ('TK','T3',23540,23240,[],{'sideWeapon1':15750,'sideWeapon2':18950}),
  ('ME','M3',22890,11290,[11800,11950,12400,12400],{'sideWeapon1':15750,'sideWeapon2':18950,'topWeapon1':20130}),
  ('BS','B1',21260,10470,[11800,11800,12100,12550],{'sideWeapon1':15450,'sideWeapon2':16950,'topWeapon1':19550,'drone':13970})]}}
STAT=('HPBase','energyBase','heatBase','resist3','resist2','resist1')
ROLE={'TK':'tank','ME':'mech','BS':'boss'}

def materialize(record,spec,raw,mapping,vm,codes):
    g=record['grid'];tier=record['tier']
    check(record['round']==1 and tier in (2,3) and record['team']==1,'unexpected source identity')
    check(len(g['groups'])==3 and len(spec['roles'])==3,'expected three evidence groups')
    check(spec['scale']==1.5,'unexpected local scale hypothesis')
    layout={'X1':g['ordinary_block_visual_cells'],'XX':g['gate_wall_inferred_cells']}
    db={};rosters=[];review=[]
    for grp,(role,code,torso,leg,mods,weapons) in zip(g['groups'],spec['roles']):
        check(codes[code]['subType']==ROLE[role],'wrong map type')
        check(len(grp['observed_unit_hud'])==1 and grp['cells'],'group has no representative HUD')
        h=grp['observed_unit_hud'][0];observed=[h['hp'],h['energy'],h['heat']]+(h['resistance_e_h_p'] or [None,None,None])
        parts=[];named=[];sums=[0]*6
        choices={'torso':torso,'leg':leg,**{f'module{i+1}':v for i,v in enumerate(mods)},**weapons}
        check(len(mods)<=8 and len(weapons)>0,'incomplete candidate')
        weight=0
        for slot,old in sorted(choices.items()):
            typ=re.sub(r'\d+$','',slot);row=raw[old];local=mapping.get(old,vm.get(old))
            check(local is not None and row['type']==typ,'incompatible item')
            check(old not in vm or role=='TK' and typ in ('torso','leg'),'vehicle ID escaped')
            weight+=row['weight']; weapon=typ in ('sideWeapon','topWeapon','drone')
            if typ in ('torso','leg','module'):
                for i,k in enumerate(STAT):
                    if typ!='leg' or i not in (1,2):sums[i]+=row[k]
            color=21 if role=='BS' and typ=='torso' else 0
            parts.append({'slot':slot,'item':local,'color':color,'colorEvidence':'candidate' if color else 'unknown','weaponEvidence':'candidate-unverified' if weapon else 'not-applicable'})
            dbrow={k:row[k] for k in ('type','weight',*STAT)};dbrow['itemID']=local
            check(str(local) not in db or db[str(local)]==dbrow,'duplicate local ID drift');db[str(local)]=dbrow
            named.append({'slot':slot,'original':old,'installed':local,'name':row['fullName'],'PR':power_rating(row),'art':row['_grp']})
        check(weight<=1000,'candidate exceeds weight capacity')
        projected=[math.floor(x*spec['scale']+.5) for x in sums[:3]]+sums[3:]
        check(all(a is None or a==b for a,b in zip(observed,projected)),f'observed HUD mismatch {record["id"]} {role}')
        # Numeric projected resistances are required by D52's runtime-shaped
        # detached gate even where the *original* resistance is unobserved.
        # Evidence remains explicitly separate below; never impute observations.
        target=dict(zip(('hp','energy','heat'),projected[:3]));target['resistanceEHP']=projected[3:]
        rosters.append({'type':role,'mapCount':len(grp['cells']),'members':[{'target':target,'parts':parts}]})
        layout[code]=grp['cells'];review.append({'role':role,'cells':grp['cells'],'observed_hud':observed,'candidate_hud':projected,'raw':sums,'representative_hud_seconds':h['seconds'],'all_cell_equal':'hypothesis: one observed representative per role','parts':named,'weight':weight,'weapon_identity':'unverified candidate','not_capture_equivalent':True})
    occupied=[g['start']]+[x for cells in layout.values() for x in cells]
    check(len(occupied)==len(set(occupied)) and all(1<=x<=g['rows']*g['columns'] for x in occupied),'invalid map occupancy')
    text='|'.join(k+'_'+'_'.join(map(str,sorted(v))) for k,v in sorted(layout.items()))
    c={'provenance':'video-derived-candidate','version':1,'raidID':1900001000+tier*10+1,'recordID':record['id'],'currentLevel':tier-1,'mechsPerPlayer':1,'multiplier':spec['scale'],'multiplierEvidence':'hypothesis','mapLayout':{'themeID':spec['theme'],'layout':{'rows':g['rows'],'columns':g['columns'],'startLocation':g['start'],'layout':text}},'rosters':sorted(rosters,key=lambda x:x['type'])}
    c['key']=key_for(c)
    return {'candidate':c,'expectedKey':c['key'],'itemsDB':db,'mapCodes':{k:codes[k] for k in layout},'review':review,'themeEvidence':spec['themeEvidence'],'activationAllowed':False,'originalCoverage':'representative HUD only; no verified weapon identities, no actual Android test'}

def review(native_root=ROOT,data_root=ROOT/'data'):
    raw,mapping,vm,codes=load_native(native_root)
    records={r['id']:r for r in load_json(data_root/'raid_video_observations.json')['records']}
    out=[materialize(records[k],v,raw,mapping,vm,codes) for k,v in SPECS.items()]
    check(len({x['candidate']['raidID'] for x in out})==2,'duplicate candidate ID')
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native-root',type=Path,default=ROOT);p.add_argument('--data-root',type=Path,default=ROOT/'data');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=review(a.native_root.resolve(),a.data_root.resolve());a.output.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
    print('PASS 2 detached candidates / 6 representative group HUDs / 11 candidate encounters, observed fields only; activation disabled',[(x['candidate']['recordID'],x['expectedKey'],[(e['role'],e['weight']) for e in x['review']]) for x in r])
if __name__=='__main__':main()
