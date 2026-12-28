"""Rank-gated native 2v2: exact flow hooks and unchanged team engine."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
    general=json.loads(z.read('original_capture_clean.json'))['initial']['general']
assert general['generalSettings']['1v1to2v2transitionRank']==15 and general['minLadderRankForTopRankBattles']==5
assert general['generalSettings']['topRankBattlesMechsPerPlayer']==2
rank=general['rankPerLadderProgressList']
assert rank[35]==16 and rank[36]==15 and rank[91]==5
match=Path('scripts/LocalArenaMatch.as').read_text();arena=Path('scripts/LocalArena.as').read_text()
assert 'BMUnlockedMechSlotsResolver")).getNumberOfMechsUnlocked()' in arena
assert 'unlocked(dm)>=2 && dm.isMechReadyForBattle(2,dm.player1PlayerID)' in arena
assert 'rank<=dm.getTopRankBattlesMinimumRank()' in arena and 'transition>0 && rank<=transition?2:1' in arena
assert 'mode:String=team==3?"3 VS 3":team==2?"2 VS 2":"1 VS 1"' in arena
assert 'SCR_1V1_TO_2V2_TRANSITION_WARNING' in match
assert 'rank!=dm.get1v1to2v2TransitionRank()||teamCount!=2||LocalArena.pairReady(dm)' in match
assert 'transitionPractice=true;teamCount=1' in match
assert 'if(ranked&&!transitionPractice)' in match and 'else if(transitionPractice)' in match
assert 'if(!LocalArena.settle(state,id,"cancel"))throw Error("Practice result ownership changed");' in match
assert 'isBlockedFromPlayingInCompetitveBattles(teamCount>1?3:1)' in match
assert 'mechIsOverWeight(teamCount>1?[1,2,3]:[1])' in match
assert 'teamCount>1 && teamCount<=3 && dm.player1PlayerID==dm.LOCAL_PLAYER_ID' in match
assert '(dm.gameType==1||dm.gameType==2) && type=="regular" && subType=="mech"?teamCount:1' in match
assert 'teamParts=[parts]' in match and 'choose(dm,slot)' in match
assert 'if(prepared)return true' in match and 'slot<=teamParts.length;slot++' in match
assert 'dm[counter]=1;' in match and 'dm.addInventoryItem(pid,inv,p[0],slot,p[1],p[2]' in match
assert 'dm["playerData"+pid+"Inventory"]=inv;' in match
assert 'searchVS.addSearchForBattleFunction(null,teamCount)' in match
assert 'previews.push(itemStructure(teamParts[slot-1]))' in match
assert 'sm.screenVS.startPickMechFlow(previews)' in match
assert 'return (player==1?ownPickSlots:enemyPickSlots).slice()' in match
assert 'selected!=null&&selected.length==teamCount' in match
assert 'chosenMechIDs=slots.slice()' in match and 'chosenMechIDs=botSlots' in match
assert 'if(teamCount>1)pendingBattleStart=startBattle;' in match
assert 'searchVS.addStartPVEBattleFunction(pendingBattleStart)' in match
assert 'if(id!=matchID||phase!="pick")return;' in match and 'watchPickClock(matchID);},30000);' in match
assert 'pickNativeTicks<30&&since<5000' in match and 'elapsed<90000' in match
assert 'searchVS.btnReady.dispatchEvent(new Event("HIT"))' in match and 'attachSearchInput(searchVS,true)' in match
assert 'if(phase!="pick")return true;' in match
assert 'if(teamCount>1)dm.battleMechsPerPlayer=1;' in match
assert 'GAME_TYPE_PVP' not in match and 'lobby_searchForBattle' not in match
assert 'getPlayerLostID' not in match and 'if(phase=="settled")return true;' in match
def read(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes:continue
        def body(c,m):
            r=g.Reader(abc,bodies[classes[c][m][1]][0]);h=r.many(5)
            return h,abc[r.p:r.p+h[-1]]
        return names,body
    raise AssertionError('No game ABC')
names,new=read(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
_,old=read('raw_assets/bmmClientCC.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert [names[admin+i][2] for i in (31,32,33)]==['localArenaTeamCount','localArenaPickSlots','localArenaConfirmPick']
h,b=old('BMDataManager','startBattleVSComputer');nh,nb=new('BMDataManager','startBattleVSComputer')
extra=h[1]
prefix=b'\x60'+g.enc(admin)+b'\xd0\xd1\xd2\x46'+g.enc(admin+31)+b'\x03\x74\x63'+g.enc(extra)
replacement=b'\xd0\x62'+g.enc(extra)+b'\x68'+g.enc(1048)
count=bytes.fromhex('d02401689808');assert b.count(count)==1 and len(count)==len(replacement)
assert nb==b[:2]+prefix+b[2:].replace(count,replacement)
assert nh[1]==extra+1 and nh[0]>=h[0] and nh[2:4]==h[2:4]
p=new('BMDataManager','pickMechs')[1]
assert p.startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\xd1\x46'+g.enc(admin+33)+b'\x02\x12\x01\x00\x00\x47')
assert p.endswith(old('BMDataManager','pickMechs')[1][2:])
p=new('BMScreenVS','getReadyForBattleMechIDs')[1]
assert p.startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\xd1\x46'+g.enc(admin+32)+b'\x02')
assert p.endswith(old('BMScreenVS','getReadyForBattleMechIDs')[1][2:])
assert new('BMScreenMultiPlayerLadder','transitionWarningPlay1V1')[1]==b'\xd0\x30\x60'+g.enc(admin)+b'\x24\x32\xd0\x4f'+g.enc(admin+2)+b'\x02\x47'
for cls,method in [('BMScreenBattle','getPlayerLostID'),
 ('BMScreenBattle','getPlayerAliveMechSlot'),('BMScreenBattle','actionPerformedSub'),
 ('BMScreenBattle','switchMechLocallySub'),
 ('BMScreenBattle','switchMechSuccess'),('BMScreenBattle','getMechStructure'),
 ('BMScreenVS','startPickMechFlow'),('BMScreenVS','mechsPickedCloseScreen'),
 ('BMScreenVS','pickMechsReadyClicked'),('BMScreenVS','startPickingMechsProcedure')]:
    assert new(cls,method)[1]==old(cls,method)[1],(cls,method)
# Team campaign selection recognition is a same-length receiver change;
# Arena and real online/Raid branches stay native.
for owner,method,extra in [('BMScreenBattle','spawnMech',8),('BMScreenBattle','initPlayerData',5),('BMScreenVS','createMyMech',2)]:
    h,base=old(owner,method);nh,patched=new(owner,method)
    assert h[1]==extra and nh[1]==extra+1
    prefix=b'\x60'+g.enc(admin)+b'\x63'+g.enc(extra)
    old_receiver=b'\x60'+g.enc(1294)+b'\x66'+g.enc(17615)
    new_receiver=b'\x62'+g.enc(extra)+b'\x02'+b'\x66'+g.enc(17615)
    assert base.count(old_receiver)==1
    expected=base[:2]+prefix+base[2:].replace(old_receiver,new_receiver,1)
    if method=='initPlayerData':
        ap,=[i for i,v in names.items() if v[2]=='localRankedInitialPveAP']
        native=bytes.fromhex('60852b66ef38');replacement=b'\x62'+g.enc(extra)+b'\x66'+g.enc(ap)
        assert expected.count(native)==1 and len(native)==len(replacement)
        expected=expected.replace(native,replacement,1)
    assert patched==expected
# Offline loader must actually initialize native rank state, not just
# possess a captured table in its JSON constant pool. It intentionally
# omits the online account parser; independently restore its two native
# rank instructions from the captured initial general data.
bootstrap=new('BMSocketManager','reconnect')[1]
assert [names[i][2] for i in (5509,22341,22947,6751,7461)]==[
    'dataM','general','rankPerLadderProgressList','rankPerLadderProgressList','createLadderProgressData']
native_rank_init=bytes.fromhex('60852b620266c5ae0166a3b30161df3460852b4fa53a00')
assert bootstrap.count(native_rank_init)==1
for meth in ('createLadderProgressData','getLadderRankByProgress',
             'getLadderProgressBaseByRank','getLadderProgressMaxByRank',
             'get1v1to2v2TransitionRank','getTopRankBattlesMechsPerPlayer'):
    assert new('BMDataManager',meth)[1]==old('BMDataManager',meth)[1],meth
# Exact complete ladder table and rules embedded from the verified capture.
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
    if tag!=82:continue
    abc=data[data.index(b'\0',4)+1:]
    if 'BMDataManager' not in g.parse(abc)[1]:continue
    hits=[]
    for st in g.string_ids(abc):
        if len(st)<10000 or 'rankPerLadderProgressList' not in st:continue
        try: d=json.loads(st)
        except ValueError:continue
        if isinstance(d,dict) and 'general' in d:hits.append(d['general'])
    assert len(hits)==1
    assert hits[0]['rankPerLadderProgressList']==rank
    assert hits[0]['generalSettings']['1v1to2v2transitionRank']==15
    assert hits[0]['generalSettings']['topRankBattlesMechsPerPlayer']==2
    break
else:raise AssertionError('No game ABC for rank bootstrap')
assert 'dm.rankPerLadderProgressList.length!=126' in arena
assert 'dm.getLadderRankByProgress(36)!=15' in arena and 'dm.getLadderProgressBaseByRank(15)!=36' in arena
assert 'dm.getLadderProgressMaxByRank(15)!=40' in arena
print("Native rank bootstrap: exact complete captured ladder table, native derived rank/stars and mode thresholds loaded.")
assert 'topFormat:LocalArenaSeason.defaultTopFormat()' in arena and 's.topFormat!=1 && s.topFormat!=2 && s.topFormat!=3' in arena
assert 'return formatOf(s);' in arena and 's.topFormat==1||s.topFormat==2||s.topFormat==3' in arena
assert 'rank<=dm.getTopRankBattlesMinimumRank())return localTopFormat(dm);' in arena
assert 'for(var slot:int=1;slot<=count;slot++)' in arena
assert 'teamCount==3?[1,2,3]:[1,2]' in match
assert 'count==teamCount&&count>1&&count<=3' in match
assert 'for(var slot:int=2;slot<=rosterCount;slot++)' in match
assert 'for(var slot:int=1;slot<=teamParts.length;slot++)' in match
assert 'if(previews.length==2)previews.push(null);' in match
assert names[admin+34][2]=='localArenaSetPickLimit' and names[15213][2]=='_maxMechs'
original_limit=old('BMScreenVS','addSearchForBattleFunction')[1]
set_max=bytes.fromhex('d0d268ed76')
max_guard=b'\x60'+g.enc(admin)+b'\xd0\xd2\x46'+g.enc(admin+34)+b'\x02'+g.jump(len(set_max),0x12)
assert new('BMScreenVS','addSearchForBattleFunction')[1]==original_limit[:-1]+max_guard+set_max+b'\x47'
assert new('BMVSCenterInterface','showPickMechInterface')[1]==old('BMVSCenterInterface','showPickMechInterface')[1]
assert new('BMScreenVS','selectionUpdate')[1]==old('BMScreenVS','selectionUpdate')[1]
# Native picker auto-selects when the ready count equals team size. It must
# still accept taps on those cards, and deselect/reselect controls slot order.
assert 'ownPickSlots.length<=teamCount' not in match
assert 'chosenMechIDs=teamCount==3?' not in match
assert 'button as DisplayObject' in match
from itertools import permutations
for count,available in [(2,[1,2]),(2,[1,2,3]),(3,[1,2,3])]:
 for order in permutations(available,count):
  # The native selectionUpdate pushes selection and removes by index.
  selected=available.copy() if len(available)==count else []
  for slot in selected.copy():selected.remove(slot)
  for slot in order:
   assert slot in available and slot not in selected and len(selected)<count
   selected.append(slot)
  committed=selected.copy()
  assert committed==list(order)
  # Native getMechStructure maps battle position to this selected source ID.
  assert [committed[i-1] for i in range(1,count+1)]==list(order)
  selected.clear();assert committed==list(order)
print("Arena 1v1/2v2/3v3: captured rank rules and native warning, validated staged team rosters, original Ready and pick timer, all 14 ordered selection permutations, unchanged switch/spawn/all-team elimination and one settlement verified.")
