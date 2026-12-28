"""Build detached exact-HUD public-video candidate reviews, never game data.

Uses the original public item catalog and active/remapped ID generator; no
private capture files or audit results and no actual save/mission mutation.
Each native tile and part slot remains a hypothesis, even if HUD is exact.
"""
from __future__ import annotations
import argparse, json, math, os, re, sys, zlib
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]

def check(ok,msg):
    if not ok: raise ValueError(msg)

def load_json(p): return json.loads(p.read_text())
def packed(v): return json.dumps(v,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def key_for(c):
    m=c['mapLayout']['layout']
    body=[c['provenance'],c['version'],c['raidID'],c['recordID'],c['currentLevel'],c['mechsPerPlayer'],c['multiplier'],c['multiplierEvidence'],c['mapLayout']['themeID'],m['rows'],m['columns'],m['startLocation'],m['layout']]
    for r in c['rosters']:
        group=[r['type'],r['mapCount']]
        for member in r['members']:
            t=member['target'];parts=[[p['slot'],p['item'],p['color'],p['colorEvidence'],p['weaponEvidence']] for p in member['parts']]
            group.append([t['hp'],t['energy'],t['heat'],t['resistanceEHP'],parts])
        body.append(group)
    h=2166136261
    for ch in packed(body): h=(h*31+ord(ch))&0xffffffff
    return f"visual-v1:{c['raidID']}:{h:08x}"


def load_native(native_root):
    """Use actual public generator and native schema, not copied ID guesses."""
    old=Path.cwd();sys.path.insert(0,str(native_root/'scripts'))
    try:
        os.chdir(native_root)
        import offline_catalog as c
        from offline_vehicles import FIRST,CHAINS,power_rating
        active,mapping,_=c.catalog();raw={r['itemID']:r for r in c.decode(zlib.decompress(c.SOURCE.read_bytes()))}
        check(len(raw)==36269 and len(active)==25261 and len(mapping)==25261,'catalog coverage drift')
        native=set(c.native_ids());vm={}
        for kind,pair in CHAINS.items():
            for typ,chain in zip(('torso','leg'),pair):
                rows=sorted((r for r in raw.values() if r['chainID']==chain),key=power_rating)
                check([power_rating(r) for r in rows]==list(range(1,152)),'vehicle chain coverage')
                check(all(r['type']==typ and r['isDeprecated'] and not r['isInShop'] and r['damageType']==int(kind[-1]) for r in rows),'vehicle metadata drift')
                for r in rows:vm[r['itemID']]=FIRST+len(vm)
        check(len(vm)==1812 and not set(vm.values())&set(mapping.values()) and not set(vm.values())&native,'reserved vehicle collision')
        data=c.CLIENT/'managers/BMDataManager.as'
        s=data.read_text();code_db={}
        for match in re.finditer(r'this\.missionMapObjectDB\["([A-Z0-9]+)"\] = \{([\s\S]*?)\};',s):
            text=match.group(2);typ=re.search(r'"type":"([^"]+)"',text);sub=re.search(r'"subType":"([^"]+)"',text)
            if typ: code_db[match.group(1)]={'type':typ.group(1),'subType':sub.group(1) if sub else None}
        sp=(c.CLIENT/'managers/singlePlayer/BMSinglePlayerManager.as').read_text()
        for theme,ident in [('LAVA',5),('WASTELAND',6)]:check(f'MAP_THEME_{theme}:uint = {ident};' in sp,'native theme changed')
        raid=(c.CLIENT/'managers/raid/BMRaidData.as').read_text()
        base=(c.CLIENT/'screens/missionBaseMap/BMScreenMissionBaseMap.as').read_text()
        check('return dataM.raidData.mechsPerPlayer;' in base and 'return BMSinglePlayerManager.MECHS_PER_STORY_ID[this.storyID];' in base,'Raid team override changed')
        check('if(dataM.raidData.isRaidInProgress())' in base and '_loc6_ = 21;' in base,'Raid boss map color path changed')
        check('if(this.currentLevel <= 1)' in raid and 'if(this.currentLevel <= 3)' in raid and 'MISSION_COLOR_INSANE' in raid,'Raid tier color path changed')
        battle=(c.CLIENT/'mobiles/BMMechBattleData.as').read_text()
        mult=battle.split('public function applyDifficultyMutliplier',1)[1].split('public function crash',1)[0]
        check('param2:Boolean = false' in mult and 'this.generalDamageRatio = _loc3_;' in mult and 'this.stompDamageRatio = _loc3_;' in mult,'native damage scale changed')
        for field in ('HPMax','heatMax','heatCooling','energyMax','energyRegeneration'):
            check(re.search(r'this\.'+field+r' = Math\.round\(this\.'+field+r' \* _loc[34]_\);',mult) is not None,'native round/scale changed: '+field)
        check('resist1' not in mult and 'resist2' not in mult and 'resist3' not in mult,'resistance scale changed')
        screen=(c.CLIENT/'screens/BMScreenBattle.as').read_text()
        check('_loc21_ = dataM.computerDifficultyMultiplier;' in screen and '_loc6_.applyDifficultyMutliplier(_loc21_);' in screen,'native mission multiplier route changed')
        check('if(dataM.raidData.isRaidInProgress())' in screen,'Raid boss fixed-stat skip changed')
        check('this.HPMax = _loc2_.HPBase;' in battle and 'this.HPMax += _loc2_.HPBase;' in battle and 'this.energyMax += _loc2_.energyBase;' in battle and 'this.heatMax += _loc2_.heatBase;' in battle,'native item sums changed')
        # Native early tutorial/first-wins/low-level overrides are real and
        # must be checked on an established synthetic guest runtime later.
        check('_loc9_.winsVSComputer' in screen and '_loc9_.level <= 4' in screen,'early level guard changed')
        return raw,mapping,vm,code_db
    finally:os.chdir(old);sys.path.pop(0)


def hud_tuple(h):return [h['hp'],h['energy'],h['heat'],*h['resistance_e_h_p']]

def check_one(r,record,raw,mapping,vm,codes):
    check(r['provenance']=='video-derived-candidate' and r['activatable'] is False,'not disabled candidate')
    check(r['round']==record['round']==1 and r['tier']==record['tier'] and r['tier'] in (5,6) and r['team']==record['team']==1,'source record mismatch')
    check(r['multiplier']==2 and r['theme_id']==r['tier'],'hypothesis not expected')
    check(r['candidate_raid_id']==1900000000+r['round']*1000+r['tier']*10+r['team'],'foreign candidate ID')
    g=record['grid'];targets={}
    for group in g['groups']:
        check(len(group['cells'])==len(group['observed_unit_hud'])==1,'only fully observed solo targets here')
        targets[group['cells'][0]]=hud_tuple(group['observed_unit_hud'][0])
    claimed_cells=[e['cell'] for e in r['enemies']];check(set(claimed_cells)==set(targets) and len(claimed_cells)==len(set(claimed_cells)),'missing/duplicate groups')
    check(set(map(int,r['native_map_codes_hypothesis']))==set(targets),'map code cell mismatch')
    layout={'X1':g['ordinary_block_visual_cells'],'XX':g['gate_wall_inferred_cells']};role_groups={};item_db={};evidence=[]
    role_name={'TK':'tank','ME':'mech','BS':'boss'}
    for e in sorted(r['enemies'],key=lambda x:x['cell']):
        cell=e['cell'];role=e['role'];code=r['native_map_codes_hypothesis'][str(cell)]
        check(role in role_name and code in codes and codes[code].get('subType')==role_name[role],'native visual code type mismatch')
        layout.setdefault(code,[]).append(cell);check(e['target']==targets[cell],f'public HUD target mismatch {cell}')
        check(bool(e['weapon_evidence']),'missing weapon evidence label')
        parts=[];sums=[0]*6;weapon_count=0;named=[]
        for slot,pair in sorted(e['parts'].items()):
            check(isinstance(pair,list) and len(pair)==2,'bad ID pair');original,local=pair
            m=re.fullmatch(r'(torso|leg|module[1-8]|sideWeapon[1-4]|topWeapon[1-2]|drone)',slot)
            check(m and original in raw and local==mapping.get(original,vm.get(original)),'inactive or mis-mapped candidate item')
            typ=re.sub(r'\d+$','',slot);row=raw[original];check(row['type']==typ,'candidate native type/slot mismatch')
            tier_offsets={0:0,1:10,2:30,3:60,4:100,10:150}
            check(tier_offsets[row['specialStatus']]+row['displayLevel']==r['power_rating_hypothesis'],'selected item not same PR hypothesis')
            # Enemy-only reserved identities may NEVER enter normal catalog.
            if original in vm:check(role=='TK' and typ in ('torso','leg') and row['isDeprecated'] and not row['isInShop'],'invalid vehicle use')
            weapon=typ in ('sideWeapon','topWeapon','drone');weapon_count+=int(weapon)
            if typ in ('torso','leg','module'):
                for i,k in enumerate(('HPBase','energyBase','heatBase','resist3','resist2','resist1')):
                    if typ!='leg' or i not in (1,2):sums[i]+=row[k]
            part={'slot':slot,'item':local,'color':21 if role=='BS' and typ=='torso' else 0,'colorEvidence':'candidate' if role=='BS' and typ=='torso' else 'unknown','weaponEvidence':'candidate-unverified' if weapon else 'not-applicable'};parts.append(part)
            rec={k:row[k] for k in ('type','weight','HPBase','energyBase','heatBase','resist3','resist2','resist1')};rec['itemID']=local
            check(str(local) not in item_db or item_db[str(local)]==rec,'duplicate installed ID with different rows');item_db[str(local)]=rec
            named.append({'slot':slot,'original':original,'installed':local,'name':row['fullName'],'art':row['_grp']})
        check('torso' in e['parts'] and 'leg' in e['parts'] and weapon_count>0,'nonplayable candidate loadout')
        check(sums==e['raw'],f'raw stat mismatch {cell}')
        projected=[math.floor(i*r['multiplier']+.5) for i in sums[:3]]+sums[3:]
        check(projected==targets[cell],f'projected stat mismatch {cell}')
        target=dict(zip(('hp','energy','heat'),projected[:3]));target['resistanceEHP']=projected[3:]
        member={'target':target,'parts':parts}
        if role in role_groups:check(role_groups[role]['members'][0]==member,'native groups need same roster across cells')
        else:role_groups[role]={'type':role,'mapCount':0,'members':[member]}
        role_groups[role]['mapCount']+=1
        evidence.append({'cell':cell,'role':role,'hud':projected,'parts':named,'weapon_evidence':e['weapon_evidence']})
    check(set(role_groups)=={'TK','ME','BS'},'candidate roles incomplete')
    check(codes.get('X1',{}).get('type')=='regularBlock' and codes.get('XX',{}).get('type')=='invisibleBlock','native obstacle definition drift')
    # Native BMRaidData counts only the first matching subtype for each role:
    # one subtype token per role in a candidate, no mixed label ambiguity.
    for role,sub in role_name.items():check(sum(codes[k].get('subType')==sub for k in layout)==1,'mixed subtype codes in one role')
    text='|'.join(k+'_'+'_'.join(map(str,sorted(v))) for k,v in sorted(layout.items()))
    c={'provenance':'video-derived-candidate','version':1,'raidID':r['candidate_raid_id'],'recordID':r['record_id'],'currentLevel':r['tier']-1,'mechsPerPlayer':1,'multiplier':r['multiplier'],'multiplierEvidence':'hypothesis','mapLayout':{'themeID':r['theme_id'],'layout':{'rows':g['rows'],'columns':g['columns'],'startLocation':g['start'],'layout':text}},'rosters':[role_groups[k] for k in sorted(role_groups)]}
    c['key']=key_for(c)
    return {'candidate':c,'expectedKey':c['key'],'itemsDB':item_db,'mapCodes':{k:codes[k] for k in layout},'review':evidence,'activationAllowed':False}


def review(native_root,data_root):
    raw,mapping,vm,codes=load_native(native_root)
    ledger=load_json(data_root/'raid_video_observations.json');src=load_json(data_root/'raid_native_candidate_public.json')
    check(src['schema_version']==1,'invalid candidate data');byid={r['id']:r for r in ledger['records']};out=[]
    for r in src['records']:
        check(r['record_id'] in byid,'unknown public source');out.append(check_one(r,byid[r['record_id']],raw,mapping,vm,codes))
    check(len(out)==2 and len({o['candidate']['raidID'] for o in out})==2,'candidate count/identity')
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native-root',type=Path,default=HERE);p.add_argument('--data-root',type=Path,default=HERE/'data');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=review(a.native_root.resolve(),a.data_root.resolve());a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print('PASS public native candidate item crosswalk, exact per-cell six-stat projections, known native map code hypotheses, distinct pinned source identities; no activation:',[(r['candidate']['recordID'],r['expectedKey'],len(r['review'])) for r in result])
if __name__=='__main__':main()
