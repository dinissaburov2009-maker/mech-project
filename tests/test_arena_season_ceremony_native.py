"""Static source safety and compiled helper ABI; no Android runtime assertion."""
from pathlib import Path
import re,sys,struct,json,zipfile
root=Path(__file__).resolve().parents[1]
src=(root/'scripts/LocalArenaSeasonCeremony.as').read_text()
draft=(root/'scripts/LocalArenaSeasonCeremonyDraft.as').read_text()
season=(root/'scripts/LocalArenaSeason.as').read_text()
routes=(root/'scripts/fix_admin_ui.py').read_text()
assert 'ENABLED:Boolean=false;' in src and 'MECH_ARENA_SEASON_CEREMONY_LAB' in routes
assert season.count('LocalArenaSeasonCeremony.offer(screen);')==1
assert 'screen.txtSeasonTimeLeft.text=timeText(q);\n        LocalArenaSeasonCeremony.offer(screen);' in season
assert 'LocalArenaSeasonCeremonyDraft.as' in routes
assert 'targets.length===1&&targets[0]==="screenMultiPlayerLadder"' in src
assert 'LocalArenaMatch.active' in src and 'LocalArenaReplay.isPlaying()' in src and 'sm.isBattleOpened()' in src
assert 'root.profile.freePackages!==dm.myProfile.getFreePackagesString()' in src
assert 'Number(machine.imageID)!==Number(row.box)-400' in src
assert 'OfflineCatalog.imported(item)' in src and 'dm.itemsDB[item]' in src
assert 'rankArt(active,int(selected.highest))' in src and 'rankArt(active,int(selected.closing))' in src
assert 'stars retained at rollover' in src and 'Current rank' in src and 'd.totalStarsPerLadderProgressList[int(selected.closing)]' in src
assert 'active.btnClaim.text="CONTINUE"' in src and 'Shop / Unclaimed Boxes' in src
assert 'if(step<3){step++;render();return;}\n            acknowledge();close();' in src
assert 'LocalArenaSeasonCeremonyDraft.markSeen(row,function():String{return dm.guestSharedObject.flush();})' in src
assert src.count('guestSharedObject.flush()')==1
assert 'if(had)row.ceremonySeen=old;else delete row.ceremonySeen' in draft
assert 'if(flush()!=="flushed")' in draft
assert 'lobbySeen[view]=true' in src and 'delete lobbySeen[view]' in src and 'ignored[selected.key]=true' in src
for forbidden in ['handleGotRewardData','getLadderSeasonEndRewards','ladderSeasonSubScreenClosed','tryToClaimFreeBoost',
                  '.initialize(','.showContent(','.showLastSeasonHighestLadderProgress(','.showNewSeasonStartingLadderProgress(',
                  'state.progress=','s.progress=','ladderProgress=','freePackages.push','freePackages.splice',
                  'addPlayerItemDataToInventory','saveGuestData','Math.random','makeReward','consumeReward','peekReward',
                  'remoteM','socketM','tokens=','gold=']:
    assert forbidden not in src and forbidden not in draft,forbidden
# The existing stock Shop claim path remains the only season box grant.
assert 'LocalArenaSeason.peekReward(data,id)' in routes
assert 'LocalArenaSeason.consumeReward(data,id)' in routes
assert 'LocalArenaSeason.restoreRewards(data,seasonBackup)' in routes
for ev in ('MOUSE_DOWN','MOUSE_UP','CLICK'):
    assert src.count('stageRef.addEventListener(MouseEvent.'+ev)==1,ev
    assert src.count('stageRef.removeEventListener(MouseEvent.'+ev)==1,ev
assert 'if(v)v.isInteractive=prevInteractive' in src
assert 'p.removeEventListener(Event.ENTER_FRAME,animate)' in src
assert 'pane.addEventListener(Event.REMOVED_FROM_STAGE,paneRemoved)' in src
assert 'setLadderRank(progress,view.mcRankStarsHolder,view,view.mcSizer_rank,view.txtRank,view.mcStarsBackground)' in src
assert 'getBoxGrpForVisualID(machine.imageID)' in src
assert 'elapsed*360/16000%360' in src and 'elapsed/300' in src
print('PASS source-only scoped presentation, no native claim/reset, exact queue guard, marker-only rollback, teardown and lab default.')

# Run from the repository root; the reference game's extracted files and
# original SWF are unchanged by this helper-only candidate.
if len(sys.argv)>1:
    native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/screens/ladderSeasonInfo')
    classes={
      'BMScreenLadderSeasonHighestLadderProgress':(2709,['txtTitle','txtDesc','txtRank','mcSizer_rank','mcStarsBackground','btnContinue','mcRankStarsHolder','mcRays']),
      'BMScreenLadderSeasonEndReward':(2716,['txtTitle','txtDesc','mcBoxHolder','mcBoxReflectionHolder','btnClaim']),
      'BMScreenLadderSeasonEndNewLadderProgress':(2720,['txtTitle','txtStarsColected','txtRank','mcSizer_rank','mcStarsBackground','btnContinue','mcRankStarsHolder','mcRays']),
    }
    for cls,(_,fields) in classes.items():
        raw=(native/(cls+'.as')).read_text()
        assert 'public function '+cls+'()' in raw
        assert 'make(SCREEN+"'+cls+'")' in src
        for field in fields:assert re.search(r'public var '+field+r'\s*:',raw),field
    # Native callbacks actually do grant or advance into a server-fed flow;
    # our constructor-only wrapper deliberately bypasses all of them.
    assert 'dataM.handleGotRewardData(_loc2_,_loc3_)' in (native/'BMScreenLadderSeasonEndReward.as').read_text()
    assert 'ladderSeasonSubScreenClosed(name)' in (native/'BMScreenLadderSeasonHighestLadderProgress.as').read_text()
    sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
    code_source='def parse(abc):\n'+Path('scripts/patch_code.py').read_text().split('def parse(abc):\n',1)[1].split('\ndef languages_fix',1)[0]
    code_source=code_source.replace('classes = {}','classes = {}; class_order=[]').replace('class_name = names.get(name, (0, 0, ""))[2]','class_name = names.get(name, (0, 0, ""))[2]; class_order.append(class_name)').replace('    for _ in range(count):\n        r.u()\n        r.traits()','    for class_name in class_order:\n        r.u()\n        classes[class_name].update({names[n][2]:(n,m) for n,m in r.traits()})')
    ns=dict(g.__dict__);exec(code_source,ns)
    def symbol_class(p):
        result={}
        for tag,_,b in g.read_swf(p)[2]:
            if tag!=76:continue
            at=2
            for _ in range(struct.unpack_from('<H',b)[0]):
                ident=struct.unpack_from('<H',b,at)[0];at+=2
                end=b.index(b'\0',at);result[b[at:end].decode()]=ident;at=end+1
        return result
    raw=symbol_class('raw_assets/bmmClientCC.swf');built=symbol_class(sys.argv[1])
    for name,(ident,_) in classes.items():
        key='net.battleMechsMulti.screens.ladderSeasonInfo.'+name
        assert raw[key]==ident,(key,raw.get(key),ident)
        if key in built:assert built[key]==ident
    for tag,_,b in g.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=b[b.index(b'\0',4)+1:];names,cla,bodies=ns['parse'](abc)
        if 'LocalArenaSeasonCeremony' in cla:break
    else:raise AssertionError('missing compiled ceremony helper')
    def code(cls,method):
        st,_,_=bodies[cla[cls][method][1]];r=g.Reader(abc,st);r.many(4);n=r.u();return abc[r.p:r.p+n]
    def call(cls,method,target,argc):
        ids=[i for i,v in names.items() if v[2]==target];z=code(cls,method)
        return sum(z.count(bytes([op])+g.enc(i)+bytes([argc])) for i in ids for op in (0x46,0x4f))
    for cls,method,target,argc in [
        ('LocalArenaSeason','refreshLobby','offer',1),
        ('LocalArenaSeasonCeremony','context','getTargetScreens',0),
        ('LocalArenaSeasonCeremony','candidate','choose',5),
        ('LocalArenaSeasonCeremony','rankArt','setLadderRank',6),
        ('LocalArenaSeasonCeremony','render','getBoxGrpForVisualID',1),
        ('LocalArenaSeasonCeremony','render','rankArt',2),
        ('LocalArenaSeasonCeremony','input','acknowledge',0),
        ('LocalArenaSeasonCeremony','acknowledge','completionRow',6),
        ('LocalArenaSeasonCeremony','acknowledge','markSeen',2),
        ('LocalArenaSeasonCeremony','close','removeEventListener',3),
    ]:assert call(cls,method,target,argc)>=1,(cls,method,target,argc)
    assert 'LocalArenaSeasonCeremonyDraft' in cla
    print('PASS 3 original exact SymbolClass IDs (2709/2716/2720), 10 compiled helper ABI checks; no runtime claim.')
