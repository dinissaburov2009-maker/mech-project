"""Static contracts for dormant local native art adapter; not AVM execution."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
s=(root/'scripts/LocalClanNativeShell.as').read_text()
routes=(root/'scripts/fix_admin_ui.py').read_text()
panel=(root/'scripts/LocalClanPanel.as').read_text()
assert 'ENABLED:Boolean=false' in s
assert 'MECH_CLAN_NATIVE_LAB' in routes
assert 'if(!LocalClanNativeShell.open(clanView))LocalClanPanel.open(clanView)' in routes
assert 'LocalClanPanel.openFromNative(v,action)' in s
assert 'action=="rewards"' in panel
for banned in ('clan_getClanData','remoteM','socketM','clan_acceptNewMember','saveGuestData','flush(','clanID=','clanData=','.selectTab(','.removeMe('):
    assert banned not in s,banned
for evt in ('CLICK','MOUSE_DOWN','MOUSE_UP'):
    assert s.count('stageRef.addEventListener(MouseEvent.'+evt)==1,evt
    assert s.count('stageRef.removeEventListener(MouseEvent.'+evt)==1,evt
assert 'if(v)v.isInteractive=prevInteractive' in s
assert 'd.myProfile.clanID!==0' in s
assert 'd.player1PlayerID!==d.LOCAL_PLAYER_ID' in s
assert 'LocalArenaMatch.active' in s and 'isBattleOpened()' in s
assert 'safeWeeks(d)' in s and 'LocalClanRewards.weeks(d)' in s
assert 'LocalArenaGhost.validate' in s
assert 'g.weight+" kg"' in s
for className,fields in {
  'BMScreenClanMenu':['btnClose','mcTabs','mcTabs5','mcTabB1HitArea','mcTabB5HitArea'],
  'BMScreenClanChat':['txtTitle','txtMembers','txtArenaPoints','txtWinsValue','btnSettings','btnClaimRewards','btnClanRankingList','chatInterface','winsBar'],
  'BMScreenClanMembers':['mcButtonsHolder','mcSizer_tileList'],
  'BMScreenClanBoss':['txtBossName','txtTickets','txtBossHP','txtTimerTitle','btnBattle','btnGetTickets'],
}.items():
    raw=(root/f'extracted/bmmClientCC/scripts/net/battleMechsMulti/screens/clan/{className}.as').read_text()
    assert 'public function '+className+'()' in raw
    for field in fields: assert re.search(r'public var '+field+r'\s*:',raw),field
for c in ('BMScreenClanMenu','BMScreenClanChat','BMScreenClanMembers'):
    assert f'make(SCREEN+"{c}")' in s,c
assert 'make("BMScreenClanShop")' in s and 'make("BMScreenClanBoss")' in s
assert 'setFill(next===prior?1:' in s and 'LocalClanShopPreview.open(pane)' in s
assert 'Clan War requires live authenticated members.' in s
print('Native clan shell static contract PASS; authored fields, offline guards, dormant gate and listener teardown; no Android runtime claim.')

# Compare actual symbol definitions and inspect the compiled helper's calls.
if len(__import__('sys').argv)>1:
    import runpy,struct,sys
    m=runpy.run_path('tests/test_daily_quests_native.py')
    g=m['g'];parse=m['parse_with_static']
    def symbol_class(path):
        result={}
        for tag,_,data in g.read_swf(path)[2]:
            if tag!=76: continue
            n=struct.unpack_from('<H',data)[0];at=2
            for _ in range(n):
                ident=struct.unpack_from('<H',data,at)[0];at+=2
                end=data.index(b'\0',at)
                result[data[at:end].decode()]=ident;at=end+1
        return result
    raw=symbol_class('raw_assets/bmmClientCC.swf');built=symbol_class(sys.argv[1])
    for c in ('BMScreenClanMenu','BMScreenClanChat','BMScreenClanMembers'):
        key='net.battleMechsMulti.screens.clan.'+c
        assert key in raw and raw[key]==built[key],key
    for key in ('mcClanMemberHeader_mobile','mcClanMemberHeader','mcClanMemberRow','BMScreenClanShop','BMScreenClanBoss'):
        assert key in raw and raw[key]==built[key],key
    for tag,_,data in g.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=parse(abc)
        if 'LocalClanNativeShell' not in classes:continue
        assert 'LocalClanPanel' in classes
        def body(c,n):
            start,_,_=bodies[classes[c][n][1]];r=g.Reader(abc,start);r.many(4);size=r.u();return abc[r.p:r.p+size]
        def call(code,name,argc):
            ids=[i for i,v in names.items() if v[2]==name]
            return any(bytes([op])+g.enc(i)+bytes([argc]) in code for i in ids for op in [0x46,0x4f])
        for method in ('open','close','input','blockPointer','members','overview','render','safeWeeks'):
            assert method in classes['LocalClanNativeShell'],method
        assert call(body('LocalClanNativeShell','open'),'render',0)
        assert call(body('LocalClanNativeShell','close'),'removeEventListener',3)
        assert call(body('LocalClanNativeShell','legacy'),'openFromNative',2)
        assert call(body('LocalClanNativeShell','safeWeeks'),'weeks',1)
        assert call(body('LocalClanNativeShell','members'),'validate',2)
        assert call(body('LocalClanNativeShell','render'),'open',1)
        assert call(body('LocalClanNativeShell','titan'),'balance',1)
        assert call(body('LocalClanNativeShell','titan'),'clockAt',1)
        break
    else: raise AssertionError('missing compiled native shell')
    print('Eight original authored SymbolClass IDs preserved; eight exact compiled helper calls confirmed.')

# Compare all nine exact breakpoints and contents against the authorized
# captured metadata. Three box rewards intentionally remain unclaimable.
import json,zipfile
with zipfile.ZipFile(root/'reports/capture.zip') as z:
    general=json.loads(z.read('original_capture_clean.json'))['initial']['general']
capture=general['clanRewards']
local=(root/'scripts/LocalClanRewards.as').read_text()
rules=json.loads(re.search(r'RULES:Array=(\[.*?\]);',local,re.S).group(1))
assert len(capture)==len(rules)==9
claimable=[]
for i,(row,rule) in enumerate(zip(capture,rules)):
    wins,kind,amount,_=rule
    assert row['winsRequired']==wins
    reward=row['reward']
    actual=reward[kind] if kind in ('gold','tokens') else reward['boxes'][0] if kind=='box' else reward['items'][0]['itemID']
    assert actual==amount,(rule,reward)
    if kind!='box':claimable.append(i)
assert claimable==[1,2,3,4,6,8]
assert 'if(r[1]=="box")throw Error("Original box contents not verified; reward remains pending")' in local
assert 'nativeRow.winsRequired' in s and 'reward.boxes[0]' in s and 'reward.items[0].itemID' in s
assert 'if(count>0){active.mcRewardsCounter.text=String(count)' in s
assert 'if(r[1]!="box"&&Number(w.wins)' in s
assert 'if(LocalClanNativeShell.open(view)){close();return;}' in panel
assert 'if(back&&view&&view.parent)LocalClanNativeShell.open(view);' in panel
assert 'returnToNative=false;' in panel
assert 'i!=selected||i==5' in s
assert 'LocalRaidMapSession.battleResult(Object(getDefinitionByName(PKG+\"BMDataManager\")).getInstance(),screen,result,report)' in routes
assert 'MECH_RAID_VISUAL_LAB' in routes
print('Nine exact captured milestone rows, six claimable known prizes, three guarded box rewards; native shell return/create and Raid hook coexistence PASS.')

assert 'LocalTitanTicketBridge.balance(d)' in s and 'LocalTitanTicketLedger.REQUIRED' in s
assert 'Titan battles and prizes are not activated in this build.' in s
assert '"btnGetTickets","btnBattle","mcInactiveBlock"' in s

assert 'LocalClanPanel.validState(c)' in s
assert 'data.hasOwnProperty("mechLocalClan")&&!state(dm)' in panel
assert 'Local clan data is invalid; preserved for recovery.' in panel
assert 'root.hasOwnProperty("mechLocalClan"))return;' in panel
assert 'screen!==sm.screenClanCreate' in panel
assert 's.members.length<MAX_MEMBERS' in panel
