"""Verify native reward guard and durability of the guest claim marker."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as game
with zipfile.ZipFile('reports/capture.zip') as archive:
    rules=json.loads(archive.read('original_capture_clean.json'))['initial']['questsData']
for i in (1,3,1043,1044,1045,1049,1050,1051,1130,1131,1132):
    reward=rules[str(i)]['reward']
    assert (reward['gold']>0)!=(reward['tokens']>0)
    assert not any(v for k,v in reward.items() if k not in ('gold','tokens'))
source=Path('scripts/fix_admin.py').read_text()
assert source.index('data.guestSharedObject.data.mechQuestClaims=marks') < source.index('saveLocal(data,"quests-prepaid")') < source.index('q.onClaimReward(claim,reward)')
assert 'confirmed[claimKey]==-1 || confirmed[claimKey]==d.day' in source
assert 'row.type!=prepaidQuest.type || row.amount!=prepaidQuest.amount' in source
assert 'screens.screenDisplayReward!==owner' in source
assert 'prepaidQuest=null' in source

def methods(path):
    for tag,_,data in game.read_swf(path)[2]:
        if tag!=82: continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=game.parse(abc)
        if 'BMScreenDisplayReward' not in classes: continue
        def get(c,m):
            r=game.Reader(abc,bodies[classes[c][m][1]][0]);size=r.many(5)[-1];return abc[r.p:r.p+size]
        return names,get
names,patched=methods(sys.argv[1] if len(sys.argv)>1 else game.OUT_SWF)
_,original=methods('raw_assets/bmmClientCC.swf')
reset=bytes.fromhex('d02cbc3c4fd63a01')
assert reset in original('BMDataManager','saveGuestData')
assert reset not in patched('BMDataManager','saveGuestData')
assert patched('BMDataManager','isNeedToSaveProgress')==bytes.fromhex('d0302748')
assert "requirements['minXPLevelForCampaign']=2147483647" in Path('scripts/fix_features.py').read_text()
# Verify the actual compiled runtime configuration too, not only Python source.
compiled_settings=[]
for tag,_,data in game.read_swf(sys.argv[1] if len(sys.argv)>1 else game.OUT_SWF)[2]:
    if tag!=82: continue
    abc=data[data.index(b'\0',4)+1:]
    for value in game.string_ids(abc):
        if not value.startswith('{') or 'pveOnServerRequirements' not in value: continue
        try: obj=json.loads(value)
        except (ValueError,TypeError): continue
        if 'pveOnServerRequirements' in obj: compiled_settings.append(json.loads(obj['pveOnServerRequirements']))
assert compiled_settings and all(x['minXPLevelForCampaign']==2147483647 and x['minRaidLevel']==2 for x in compiled_settings)

assert original('BMDataManager','resetGuestSharedObject')==patched('BMDataManager','resetGuestSharedObject')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
loot=bytes.fromhex('d066e773d066e97366f0bd01')
guard=b'\x60'+game.enc(admin)+b'\xd0'+loot+b'\x46'+game.enc(admin+6)+b'\x02\x12\x01\x00\x00\x47'
old=original('BMScreenDisplayReward','addRewardToProfile')
assert patched('BMScreenDisplayReward','addRewardToProfile')==old[:2]+guard+old[2:]
print('All 11 original local quest rewards; atomic guest marker, explicit reset retained, native popup guard verified.')
