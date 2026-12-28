"""Original Arena presentation, guarded order and optional source-slot picker."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
arena=Path('scripts/LocalArena.as').read_text();match=Path('scripts/LocalArenaMatch.as').read_text()
order=Path('scripts/LocalArenaOrder.as').read_text();admin_ui=Path('scripts/AdminUI.as').read_text()
for t in ['stockText("multiplayerLadder_chat")','screen.btnChatRoom.enableMe()',
          'screen.btnReplays.alpha=1','stockText("multiplayerLadder_seasonEndsIn")',
          'screen.txtSeasonTimeLeft.text=""','fight.mcBattleTypeBackground.gotoAndStop(top?"topRanks":"default")',
          'screen.btnChangeMechsOrder.visible=unlocked(dm)>=2','newInterfaceSMTV2',
          'art.mouseEnabled=false;art.mouseChildren=false','art.mcScreens.gotoAndStop("vsBattles")']:
    assert t in arena,t
assert 'LocalArenaGhostPanel.open(sm.screenMultiPlayerLadder)' in admin_ui
assert 'LocalArena.setLocalTopFormat(dm,next)' in admin_ui
assert 'screen.btnChatRoom.text="FRIENDS"' not in arena
assert 'mcSpecialOffersLocation' not in arena and 'showBigBanner' not in arena
# Current reward forecast reflects actual local payout eligibility.
assert 'row.mcReward2.visible=high' in arena
assert 'bonus.visible=high' in arena and 'cover.graphics.drawRect(98,22,28,38)' in arena
# Native 6-slot validated permutation, exactly the real editor, no remote.
for t in ['SCR_CHANGE_MECHS_ORDER','LocalArenaMatch.active','LocalCampaignResume.pending(dm)!=null','positions.length!=7',
          'n!=Math.floor(n)','seen[n]','i<=unlocked?n>unlocked:n!=i',
          'm<=dm.inventoryMaxMechs','dm.updateMechStructure(dm.LOCAL_PLAYER_ID,m)',
          'player.updateMechsWeight()','saveGuestData("local arena mech order")',
          'saved[i].playerItemID!=player.items[i].playerItemID','rebuild(dm,player,original,null)',
          'editor.mechsOrderChangeSuccess()']:
    assert t in order,t
assert 'remoteM' not in order and 'sendObjectToSocket' not in order
# Two of three actual source slots, separate opponent roster, exact selection
# mapping (no persistent equipment changes), correct tooltip and real native taps.
assert 'teamCount==2&&LocalArena.unlocked(dm)>=3&&dm.isMechReadyForBattle(3)' in match
assert 'ownPickSlots.push(3);enemyPickSlots.push(3)' in match
assert 'slot<=rosterCount' in match and 'slot<=teamParts.length' in match
assert 'seen[slot]||ownPickSlots.indexOf(slot)<0' in match
assert 'chosenMechIDs=slots.slice()' in match
assert 'LocalArenaTactics.chooseOpening(dm,ownPickSlots,enemyPickSlots,teamParts,' in match
assert 'dm.battleData.player2.chosenMechIDs=botSlots' in match
assert 'b.getMechStructure(pid,player.selectedMechID)' in match
assert 'expected.dispatchEvent(new Event("HIT"))' in match
assert 'ownPickSlots.length<=teamCount' not in match and 'button as DisplayObject' in match
assert 'expected!==pickCardButton(slot)' in match and 'lastPickSlot==slot&&now-lastPickAt<180' in match
def read(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes:continue
        def body(c,m):
            r=g.Reader(abc,bodies[classes[c][m][1]][0]);h=r.many(5);return h,abc[r.p:r.p+h[-1]]
        return names,body
    raise AssertionError('No game ABC')
names,new=read(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
_,old=read('raw_assets/bmmClientCC.swf')
a,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert names[a+35][2]=='localArenaOrder' and names[a+36][2]=='localArenaTooltipMech'
def chat_route(op):return b'\x60'+g.enc(a)+b'\x24'+bytes([op])+b'\xd0\x4f'+g.enc(a+2)+b'\x02'
assert new('BMScreenMultiPlayerLadder','chatRoomClicked')[1]==b'\xd0\x30'+chat_route(100)+b'\x47'
for method,op in [('onEnterFrameTrigger',103),('backToLadderClicked',101),('backClicked',101),('sendChatMessage',104),('findPlayerClicked',104),('battleInvitationsEnabledClicked',104),('battleInvitationsDisabledClicked',104)]:
    assert new('BMScreenMultiPlayerChat',method)[1]==b'\xd0\x30'+chat_route(op)+b'\x47'
assert new('BMScreenSearchForPlayer','searchClicked')[1]==b'\xd0\x30'+chat_route(104)+b'\x47'
raw=old('BMScreenMultiPlayerChat','refreshScreen')[1]
assert new('BMScreenMultiPlayerChat','refreshScreen')[1]==raw[:2]+b'\x27\xd5'+raw[2:-1]+chat_route(102)+b'\x47'
chat=Path('scripts/LocalArenaChat.as').read_text()
assert 'screenMultiPlayerChat.refreshScreen(false)' in chat and 'screen.channelsList.onEnterFrameTrigger()' in chat
assert 'remoteM' not in chat and 'screen.txtPlayersInLobby.text="Offline - no server"' in chat
assert 'sm.removeScreen("screenMultiPlayerLadder")' in chat and 'sm.screenMultiPlayerLadder.refreshScreen(false)' in chat
assert 'chat.disableAllButtons()' in chat and 'sm.screenMultiPlayerChat.removeMe()' in chat

assert new('BMScreenMultiPlayerLadder','changeMechsOrderClicked')[1]==old('BMScreenMultiPlayerLadder','changeMechsOrderClicked')[1]
order_code=new('BMSocketManager','inventory_changeMechsOrder')[1]
guard=b'\x60'+g.enc(a)+b'\xd1\x46'+g.enc(a+35)+b'\x01\x12\x01\x00\x00\x47'
assert order_code.count(guard)==1 and order_code.startswith(old('BMSocketManager','inventory_changeMechsOrder')[1][:5])
h,b=old('BMToolTip','displayMechEquipmentText');nh,nb=new('BMToolTip','displayMechEquipmentText')
source=bytes.fromhex('d366a706d3669e27668cac01')
prefix=b'\x60'+g.enc(a)+b'\x63'+g.enc(h[1])
mapped=b'\x62'+g.enc(h[1])+b'\xd1\xd3\x46'+g.enc(a+36)+b'\x02'
assert b.count(source)==1 and nb==b[:2]+prefix+b[2:].replace(source,g.pad(mapped,len(source)))
assert nh[1]==h[1]+1 and nh[2:4]==h[2:4]
assert new('BMScreenBattle','getMechStructure')[1]==old('BMScreenBattle','getMechStructure')[1]
print("Original Arena controls, inactive stock TV/art, guarded six-slot save, 2-of-3 native selection and battle tooltip verified.")
