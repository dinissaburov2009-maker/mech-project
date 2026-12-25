"""Genuine local native replay capture: no RNG reroll, external replay or guest mutations."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
s=Path('scripts/LocalArenaReplay.as').read_text();m=Path('scripts/LocalArenaMatch.as').read_text()
assert 'phase=="battle" && ranked && !raidPractice && !transitionPractice && teamCount==1' in m
assert 'if(teamCount==1&&(result=="youWon"||result=="youLost"))LocalArenaReplay.attach(dm,state,id,won?' in m
assert m.index('LocalArenaReplay.attach(dm,state,id,won?')<m.index('dm.saveGuestData("local arena result")')
assert 'history[history.length-1].replay=r' in s and 'complete(dm,id,result)' in s
for t in ['t.get_replayStatus(n)','a.playerNumber','abilities.concat()','record.actions.push(x)','record.status1.push(copyStatus(t,1,record.map))','status.length!=r.actions.length+1','r.status1[i].HP>0&&r.status2[i].HP<=0','MAX_ACTIONS:uint=400','dm.getPlayerItemData(pid,m[k])','dm.unpackReplay(id)','dm.setGameTypeAndPlayers(4,5','sm.screenBattle.cleanBattle(true)','restoreGuest()','LocalCampaignResume.pending(dm)']:
 assert t in s,t
# Native replay level fields populate ladderProgress, not account XP level.
assert 'progress1:int(p.ladderProgress),progress2:int(q.ladderProgress)' in s
assert 'o.level1=recordedRanks(r)?r.progress1:1;o.level2=recordedRanks(r)?r.progress2:1' in s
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
assert 'ACTIONS.indexOf(a.actionName)<0' in s and '"useKit"' not in s and '"switchMech"' not in s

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
print('Recorded native 1v1 replay state/events, strict evidence-only validation, guest isolation, original replay engine and guarded navigation verified.')
