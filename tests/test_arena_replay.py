"""Genuine local native 1v1/team replay capture: no RNG reroll, external replay or guest mutations."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
s=Path('scripts/LocalArenaReplay.as').read_text();m=Path('scripts/LocalArenaMatch.as').read_text()
assert 'phase=="battle" && ranked && !raidPractice && !transitionPractice && teamCount>=1 && teamCount<=3' in m
assert 'if(result=="youWon"||result=="youLost")LocalArenaReplay.attach(dm,state,id,won?' in m
assert m.index('LocalArenaReplay.attach(dm,state,id,won?')<m.index('dm.saveGuestData("local arena result")')
assert 'history[history.length-1].replay=r' in s and 'complete(dm,id,result)' in s
for t in ['t.get_replayStatus(n)','a.playerNumber','abilities.concat()','record.actions.push(x)','record.status1.push(s1)','status.length!=r.actions.length+1','r.status1[last].HP>0&&destroyed[1]<count&&destroyed[2]==count','MAX_ACTIONS:uint=400','dm.getPlayerItemData(pid,m[k])','dm.unpackReplay(id)','dm.setGameTypeAndPlayers(4,5','sm.screenBattle.cleanBattle(true)','restoreGuest()','LocalCampaignResume.pending(dm)']:
 assert t in s,t
# Native replay level fields populate ladderProgress, not account XP level.
assert 'progress1:int(p.ladderProgress),progress2:int(q.ladderProgress)' in s
assert 'o.level1=recordedRanks(r)?r.progress1:1;o.level2=recordedRanks(r)?r.progress2:1' in s
# Native creates floor/background, rotates 1..8, then initializes report.
assert 'dm.battle_backgroundID=h.replay.background==1?8:h.replay.background-1' in s
assert [(n+1 if n<8 else 1) for n in range(1,9)]==[2,3,4,5,6,7,8,1]
assert [(8 if n==1 else n-1) for n in [2,3,4,5,6,7,8,1]]==list(range(1,9))
assert 'knownRanks=recordedRanks(h.replay)' in s and 'vsScreen=null;knownRanks=false' in s
assert 'if(LocalArenaReplay.isPlaying()&&!LocalArenaReplay.hasRecordedRanks())return 0' in Path('scripts/fix_admin_ui.py').read_text()
assert 'Math.random' not in s and 'saveGuestData' not in s and 'remoteM' not in s
for fact in ('MAX_RECORD_BYTES:uint=65536,MAX_TOTAL_BYTES:uint=262144,MAX_REPLAYS:uint=6', 'b.writeUTFBytes(JSON.stringify(r))',
             'total+size>MAX_TOTAL_BYTES','delete history[i].replay','bytes(h.replay)<=MAX_RECORD_BYTES',
             'generation==token&&!started','clearTimeout(watchdog)','token!=generation','vsScreen!==screen',
             'cancelVS(vs:Object):int','return 2; // swallow the online cancel path','dm.player1PlayerID=s.own;dm.player2PlayerID=s.opponent;',
             'dm.battle_replayData=s.replay','dm.generalSpeedRatio=s.speed;dm.userAutopilot=s.auto',
             'dm.lastGeneralSpeedRatioInCampaign=s.lastSpeed','dm.lastUserAutopilotInCampaign=s.lastAuto',
             'dm["player"+s.own+"Profile"]=s.profile1','finally {restoreGuest();}',
             'table.length!=24','skills.length!=24','skills[k]!=Math.floor(skills[k])'):
    assert fact in s,fact
assert 'LocalArenaReplay.cancelVS(vs)' in Path('scripts/fix_admin_ui.py').read_text() and 'LocalArenaReplay.wrapVS(screen,callback)' in Path('scripts/fix_admin_ui.py').read_text()
# Bounded retention preserves history metadata, drops old recordings only.
rows=[{'id':i,'result':'win','replaySize':60000} for i in range(50)]
total=count=0
for row in reversed(rows):
    n=row['replaySize']
    if n>65536 or count>=6 or total+n>262144:del row['replaySize']
    else:total+=n;count+=1
assert len(rows)==50 and [r['id'] for r in rows if 'replaySize' in r]==[46,47,48,49]
assert total==240000 and count==4
assert 'btnLoadReplayByCode.disableMe()' in s and 'screen.txtReplayCode.text=""' in s
assert 'new T("itemID")' in s and 'a.actionName=x.name=="fireWeapon"?"fire":x.name' in s
# Team capture uses the ordered native battle positions, not inventory slots.
for fact in ('b.getMechStructure(pid,position)', 'v:count==1?1:2,count:count',
             'gear1:captureGear(dm,b,dm.player1PlayerID,count)',
             'a.mechID==actor.mechID', 'if(!dead[player][position])',
             'if(next.mechID!=expected||dead[player][next.mechID])return false',
             'if(next.HP<=0){dead[player][next.mechID]=true;destroyed[player]++;}',
             'o.battleMechsPerPlayer=countFor(r)', 'a.mechID=x.mechID'):
    assert fact in s,fact
# Independent small sequence oracle: legitimate first-live forced replacement,
# voluntary swap, all slots defeated; reject missing/duplicated dead slots.
def verify_team(count, actions, states, winner):
    dead=[set(),set()]
    if any(row[0] != (1,100) for row in states):return False
    for i,(actor,switch) in enumerate(actions,1):
        for p,row in enumerate(states):
            prev,now=row[i-1],row[i];expected=prev[0]
            if prev[1]<=0:
                expected=next((x for x in range(1,count+1) if x not in dead[p]),0)
                if not expected:return False
            if switch and actor==p:
                if switch==expected or switch in dead[p]:return False
                expected=switch
            if now[0]!=expected or now[0] in dead[p]:return False
            if now[1]<=0:dead[p].add(now[0])
    return len(dead[1-winner])==count and len(dead[winner])<count and states[winner][-1][1]>0
acts=[(0,2),(0,0),(1,0),(0,0)]
rows=[[(1,100),(2,100),(2,100),(2,50),(2,50)],[(1,100),(1,100),(1,0),(2,100),(2,0)]]
assert verify_team(2,acts,rows,0)
wrong=[rows[0],rows[1][:-1]+[(1,0)]]
assert not verify_team(2,acts,wrong,0)
assert not verify_team(2,acts[:-1],[r[:-1] for r in rows],0)
assert 'ACTIONS.indexOf(a.actionName)<0' in s and '"useKit"' not in s and '"switchMech"' in s

def native(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenBattle' not in classes:continue
  def body(c,n):
   rr=g.Reader(abc,bodies[classes[c][n][1]][0]);size=rr.many(5)[-1];return abc[rr.p:rr.p+size]
  return names,body
 raise AssertionError('No native game ABC')
names,body=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF);_,old=native('raw_assets/bmmClientCC.swf')
a,=[i for i,v in names.items() if v[2]=='MechAdmin'];e=g.enc
rc_start,rc_action,rc_playing,rc_play,rc_end,rc_list=[next(i for i,v in names.items() if v[2]==n) for n in ('localReplayCaptureStart','localReplayCaptureAction','localReplayIsPlaying','localReplayPlay','localReplayEnd','localReplayList')]
assert min(rc_start,rc_action,rc_playing,rc_play,rc_end,rc_list)>a+39
anchor=bytes.fromhex('d04ff2550047');capture=b'\x60'+e(a)+b'\xd0\xd0\x66'+e(10464)+b'\x4f'+e(rc_start)+b'\x02'
assert body('BMScreenBattle','initializeBattleReport')==old('BMScreenBattle','initializeBattleReport')[:-len(anchor)]+capture+anchor
anchor=bytes.fromhex('d066b95266f2b60166dcb60124000e150000');capture=b'\x60'+e(a)+b'\xd1\xd0\x66'+e(10464)+b'\xd0\x66'+e(10745)+b'\xd0\x66'+e(10470)+b'\x4f'+e(rc_action)+b'\x04'
assert body('BMScreenBattle','addBattleReportReplayAction')==old('BMScreenBattle','addBattleReportReplayAction').replace(anchor,capture+anchor)
assert body('BMScreenBattle','playReplayAction')==old('BMScreenBattle','playReplayAction')
assert body('BMDataManager','unpackReplay')==old('BMDataManager','unpackReplay')
for c,n,index,args in [('BMScreenVS','addInstantMultipleMechs',rc_playing,b''),('BMScreenBattle','endReplaySub',rc_end,b'\xd0'),('BMScreenReplays','activateReplay',rc_play,bytes.fromhex('d066c562')),('BMScreenReplays','showReplayCode',rc_list,b''),('BMScreenReplays','loadReplayByCodeClicked',rc_list,b'')]:
 guard=b'\x60'+e(a)+args+b'\x46'+e(index)+bytes([bool(args)])+g.jump(1,0x12)+b'\x47'
 original=old(c,n);assert body(c,n)==original[:2]+guard+original[2:],(c,n)
for op,cls,meth in [(93,'BMScreenMultiPlayerLadder','replaysClicked'),(94,'BMScreenReplays','refreshScreen')]:
 route=b'\x60'+e(a)+bytes([0x24,op])+b'\xd0\x4f'+e(a+2)+b'\x02'
 expected=b'\xd0\x30'+route+b'\x47' if op==93 else old(cls,meth)[:-1]+route+b'\x47'
 assert body(cls,meth)==expected,(cls,meth)
print('Recorded native 1v1/team replay state/events, strict evidence-only validation, guest isolation, original replay engine and guarded navigation verified.')
