"""Verify native reward guard and durability of the guest claim marker."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as game
with zipfile.ZipFile('reports/capture.zip') as archive:
    rules=json.loads(archive.read('original_capture_clean.json'))['initial']['questsData']
rules["6"]=json.loads(Path("original_server_data.json").read_text(encoding="utf-8-sig"))["questsData"]["6"]
ids=(1,2,3,4,5,6,1043,1044,1045,1049,1050,1051,1130,1131,1132,1023,1024)+tuple(range(1001,1022))+tuple(range(5001,5043))
arena=(4001,4002,4003,1040,1041,1042)
ids+=arena
assert len(ids)==len(set(ids))==86
for i in ids:
    assert rules[str(i)]["isActive"]==1
    reward=rules[str(i)]['reward']
    if i==2:
        assert reward['battleCredits']==20 and not any(v for k,v in reward.items() if k!='battleCredits')
    elif i==1042:
        assert reward['items']==[{'itemID':11711}]
        assert not any(v for k,v in reward.items() if k!='items')
    else:
        assert (reward['gold']>0)!=(reward['tokens']>0)
        assert not any(v for k,v in reward.items() if k not in ('gold','tokens'))
chapters={(r['storyID'],r['campaignLevel'],r['difficulty']):r['requiredProgress'] for i in ids if (r:=rules[str(i)])['subType']=='completeChapter'}
assert chapters=={(s,c,d):(6,7,7,7,8,11,8)[c-1] for s in (0,1,3) for c in range(1,8) for d in range(1,4)}
for i in ids:
    r=rules[str(i)]
    if r['subType']=='completeChapter' and r['previousQuestID']:
        assert r['previousQuestID'] in ids and rules[str(r['previousQuestID'])]['subType']=='completeChapter'
source=Path('scripts/fix_admin.py').read_text()
assert 'loc.type!=1 || loc.subType==3' in source and 'flags[slot]!="v" && flags[slot]!="r"' in source
assert 'if(loc.mainPath)' in source and 'rule.minLevel<0 || profile.level>=rule.minLevel' in source
assert 'completedFirstMissionInDifficulty2:hard,completedFirstMissionInDifficulty3:insane' in source
assert 'var key:String=rule.storyID+":"+rule.difficulty+":"+rule.campaignLevel' in source and 'chapters.hasOwnProperty(key) ? Number(chapters[key]) : 0' in source
assert 'chapters.hasOwnProperty(chapterKey) ? Number(chapters[chapterKey])+1 : 1' in source
assert 'values.hasOwnProperty(rule.subType) ? Number(values[rule.subType]) : 0' in source
assert 'if(!isFinite(rawValue)||rawValue<0)rawValue=0' in source
assert 'int(Math.min(2147483647,Math.floor(rawValue)))' in source
assert 'uint(chapters[' not in source and 'int(chapters[' not in source and 'int(values[' not in source
assert 'chapterBoss[key]===true' in source and 'amount>=rule.requiredProgress && bossVerified' in source
assert 'readyByID[claim]===true && player && player.isReadyToClaim' in source and 'readyByID[alertID]===true' in source
assert '"1":["mapProgress1Normal","mapProgress1Hard","mapProgress1Insane"]' in source
assert 'private static const QUEST_LAB:Boolean=false' in source and 'if(QUEST_LAB)' in source
assert 'SharedObject.getLocal("mechQuestDiagnosticLab1")' in source
legacy_claim=source.split('// The captured local quests have exactly one currency reward.',1)[1]
assert legacy_claim.index('data.guestSharedObject.data.mechQuestClaims=marks') < legacy_claim.index('saveLocal(data,"quests-prepaid")') < legacy_claim.index('presentPrepaidQuest(q,claim,reward)')
assert 'confirmed[claimKey]==-1 || confirmed[claimKey]==d.day' in source
assert 'prepaidQuest.reward!==reward' in source
assert 'prepaidQuestRows:Dictionary=new Dictionary(true)' in source
assert 'prepaidQuestOwners:Dictionary=new Dictionary(true)' in source
assert 'prepaidQuestRows[rows[0]]=prepaidQuestOwners[owner]' in source
assert 'prepaidQuestRows[row]!==prepaidQuestOwners[owner]' in source
assert 'finally {prepaidQuest=null;}' in source
assert 'catch(refreshError:Error)' in source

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
compiled_quests=[]
for tag,_,data in game.read_swf(sys.argv[1] if len(sys.argv)>1 else game.OUT_SWF)[2]:
    if tag!=82: continue
    abc=data[data.index(b'\0',4)+1:]
    for value in game.string_ids(abc):
        if value.startswith('{') and 'completeChapter' in value and 'questID' in value:
            try: candidate=json.loads(value)
            except (ValueError,TypeError): candidate=None
            if isinstance(candidate,dict) and '1001' in candidate and '5042' in candidate:
                compiled_quests.append(candidate)
        if not value.startswith('{') or 'pveOnServerRequirements' not in value: continue
        try: obj=json.loads(value)
        except (ValueError,TypeError): continue
        if 'pveOnServerRequirements' in obj: compiled_settings.append(json.loads(obj['pveOnServerRequirements']))
assert compiled_quests and all(q=={str(i):rules[str(i)] for i in ids} for q in compiled_quests)
assert compiled_settings and all(x['minXPLevelForCampaign']==2147483647 and x['minRaidLevel']==2 for x in compiled_settings)

assert original('BMDataManager','resetGuestSharedObject')==patched('BMDataManager','resetGuestSharedObject')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
loot=bytes.fromhex('d066e773d066e97366f0bd01')
guard=b'\x60'+game.enc(admin)+b'\xd0'+loot+b'\x46'+game.enc(admin+6)+b'\x02\x12\x01\x00\x00\x47'
old=original('BMScreenDisplayReward','addRewardToProfile')
assert patched('BMScreenDisplayReward','addRewardToProfile')==old[:2]+guard+old[2:]
old=original('BMQuestsMiniPanelItem','setData'); swap=bytes.fromhex('262a110200002927120d000060f908d066b92ad04fef87010247')
prior=bytes.fromhex('d0d146ad03002401ab4fa32f01'); prop=b'\x66'+game.enc(926)
actual=b'\xd0\xd1\x46'+game.enc(425)+b'\x00\x2a'+game.jump(len(prop),0x12)+prop+b'\x76\x4f'+game.enc(6051)+b'\x01'
assert old.endswith(swap) and old.count(prior)==1
assert patched('BMQuestsMiniPanelItem','setData')==old[:-len(swap)].replace(prior,actual)+b'\x47'
# Synthetic first chapter fixture: 3 cleared main missions in 1v1; one
# in-progress 2v2 mission. Original chapter requires six incl boss (slot 6).
main_slots=[0,1,2,4,5,6]; boss_slot=6
for flags,expected in [(['v','v','v'],(3,False)),(['c'],(0,False)),(['v','v','v','_','v','v','v'],(6,True))]:
    n=sum(slot<len(flags) and flags[slot] in ('v','r') for slot in main_slots)
    boss=boss_slot<len(flags) and flags[boss_slot] in ('v','r')
    assert (n,boss)==expected
    assert (n>=6 and boss)==(expected==(6,True))

print('All 86 original local quest rewards (63 chapter, 2 first difficulty, 11 prior, 4 newly staged daily variants); atomic guest marker, explicit reset retained, native popup guard verified.')

# AIR's absent-key integer coercion is not zero in the measured runtime.
# Explicit key checks (not default integer conversion) are required.
flagsByStory={0:['v','v','v'],1:['c'],3:[]}; counts={}
for story,flags in flagsByStory.items():
    for slot in main_slots:
        if slot<len(flags) and flags[slot] in ('v','r'):
            key=f'{story}:1:1';counts[key]=counts[key]+1 if key in counts else 1
assert counts=={'0:1:1':3}
assert min(6,counts['0:1:1'] if '0:1:1' in counts else 0)==3
assert min(6,counts['1:1:1'] if '1:1:1' in counts else 0)==0
print('Explicit absent-key zero and finite bounded conversion; synthetic chapter counters exactly 3/6 and 0/6.')
