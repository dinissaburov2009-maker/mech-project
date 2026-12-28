"""Read exact compiled native instruction chain and daily row metadata, not AVM execution."""
from pathlib import Path
import sys,json,zipfile,inspect
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMUpgradeManager' in classes:
            def read(name):
                start,end,h=bodies[classes['BMUpgradeManager'][name][1]];r=g.Reader(abc,start);r.many(4);n=r.u();return h,abc[r.p:r.p+n],abc[r.p+n:end]
            return names,classes,read
    raise Exception('game ABC missing')
oldn,oldclasses,old=methods('raw_assets/bmmClientCC.swf')
names,classes,new=methods(sys.argv[1])
for m in ['getUpgradeData','calcSourcePower','getPlayerItemIdsForBoost','getPlayerItemIdsForTransform','updateUpgradeChanges']:
    assert old(m)==new(m),m
enc=g.enc
cls,=[i for i,v in names.items() if v[2]=='MechAdmin']
helper,=[i for i,v in names.items() if v[2]=='localDailyFusion']
assert names[8958][2]=='updateUpgradeChanges' and names[8958][1]==names[8954][1]==names[8955][1]
# Direct call on statically resolved helper with d1 number, d2 array, d3 boolean,
# and a bound private native MethodClosure. No native onUpgardeComplete call.
reset=bytes.fromhex('d024ff68fa45d02068fb45')
tail=bytes.fromhex('60862b6025668f9301469a3f01120a000060862b66da3d4fc16a0047')
local=bytes.fromhex('d0d161fa45d0d261fb45')+b'\x60'+enc(cls)+bytes.fromhex('60852bd1d2d3d066fe45')+b'\x46'+enc(helper)+b'\x05'+reset+g.jump(len(tail),0x12)+tail+b'\x47'
check=bytes.fromhex('608e2b46b54300')+g.jump(len(local),0x11)
h,c,rest=new('doUpgarde')
assert c==b'\xd0\x30'+check+local+old('doUpgarde')[1][2:] and rest==b'\0' and h[0]>=6
assert b'\x4f'+enc(8957)+b'\0' not in local
# The actual original success UI suffix is reused, not a second mutation.
assert old('onUpgardeComplete')[1].endswith(reset+tail)
assert new('onUpgardeComplete')[1].endswith(reset+tail)
# The existing parser intentionally omits static class traits. Reuse its exact
# byte parser while retaining the static method mapping for this verification.
raw_parser="def parse(abc):\n"+Path("scripts/patch_code.py").read_text().split("def parse(abc):\n",1)[1].split("\ndef languages_fix",1)[0]
raw_parser=raw_parser.replace("classes = {}", "classes = {}; class_order=[]")
raw_parser=raw_parser.replace('class_name = names.get(name, (0, 0, ""))[2]', 'class_name = names.get(name, (0, 0, ""))[2]; class_order.append(class_name)')
raw_parser=raw_parser.replace('    for _ in range(count):\n        r.u()\n        r.traits()', '    for class_name in class_order:\n        r.u()\n        classes[class_name].update({names[n][2]:(n,m) for n,m in r.traits()})')
namespace=dict(g.__dict__);exec(raw_parser,namespace);parse_with_static=namespace['parse']
# Exact native reward binder ABI in the compiled game method. The native
# giveRewardPopup original final refresh call takes local6 array, param2,
# false. The extra call receives exact original reward param1, owner, local6.
for tag,_,data in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    abc=data[data.index(b'\0',4)+1:]; nn,cc,bb=g.parse(abc)
    if 'BMDataManager' not in cc:continue
    ident,=[i for i,v in nn.items() if v[2]=='bindQuestReward']
    off,_,_=bb[cc['BMDataManager']['giveRewardPopup'][1]]
    rr=g.Reader(abc,off);rr.many(4);size=rr.u();compiled=abc[rr.p:rr.p+size]
    tail=bytes.fromhex('60862b66863e6206d2274fbc510347')
    binder=b'\x60'+g.enc(cls)+b'\xd1'+bytes.fromhex('60862b66863e6206')+b'\x4f'+g.enc(ident)+b'\x03'
    assert compiled.endswith(binder+tail) and compiled.count(binder)==1
    break
else:raise AssertionError('missing native reward binding')
# Actual compiled helper and candidate data in appended admin ABC.
helper_present=False
quest_rows=None
for tag,_,data in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    abc=data[data.index(b'\0',4)+1:]; nn,cc,bb=parse_with_static(abc)
    if 'MechAdmin' in cc and 'localDailyFusion' in cc['MechAdmin']:
        idx=cc['MechAdmin']['localDailyFusion'][1];off,_,_=bb[idx]
        rr=g.Reader(abc,off);rr.many(4);size=rr.u();compiled=abc[rr.p:rr.p+size]
        commit_ids=[i for i,v in nn.items() if v[2]=='commitFusion']
        assert any(b'\x4f'+g.enc(i)+b'\x06' in compiled or b'\x46'+g.enc(i)+b'\x06' in compiled for i in commit_ids)
        helper_present=True
    for s in g.string_ids(abc):
        if s.startswith('{') and 'completeChapter' in s and 'questID' in s:
            p=json.loads(s)
            if '1001' in p and '5042' in p:quest_rows=p
assert helper_present, 'compiled MechAdmin helper missing'
assert quest_rows and len(quest_rows)==86
with zipfile.ZipFile('reports/capture.zip') as archive:
    src=json.loads(archive.read('original_capture_clean.json'))['initial']['questsData']
assert all(quest_rows[str(i)]==src[str(i)] for i in range(1,6))
low=json.loads(Path("original_server_data.json").read_text(encoding="utf-8-sig"))["questsData"]["6"]
assert quest_rows["6"]==low and low["maxLevel"]==7 and low["requiredProgress"]==3 and low["reward"]["tokens"]==10
assert [i for i in range(1,6) if quest_rows[str(i)]['minLevel']>=8]==[2,5]
source=Path('scripts/fix_admin.py').read_text(); module=Path('scripts/LocalDailyQuests.as').read_text()
assert 'q.parseQuestData(visibleRules)' in source
assert 'if(rule.type==1&&((rule.minLevel>=0&&profile.level<rule.minLevel)' in source
assert 'screenManager.isScreenOpened(screenClass.SCR_DISPLAY_REWARD)' in source
assert 'if(d.day!=null && day<Number(d.day))return' in source
assert 'mutate(target,sources);' in source
assert source.index('prepaidQuest=LocalDailyQuests.claimDaily')<source.index('presentPrepaidQuest(q,claim,reward);')
assert module.index('mutation();')<module.index('stageFusion(root,day,count);')<module.index('persist(dm,"local fusion quest");')
assert 'target.itemID=itemID;target.power=power;target.colorID=color;p.gold=oldGold;' in module
assert 'Consumed material in saved inventory' in module
print('Daily candidate actual compiled native entry, method closure/reset/UI/tutorial chain, 86 captured rows and exact 6 daily variants; source transactional guards checked. No AVM/runtime assertion.')
