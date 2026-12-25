"""Arena-only regular combat: exact source/native branch and result checks.

This verifies both bytecode paths against the original client. Actual AIR
victory/defeat and equipped HP are checked separately in the Android lab.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path("tools").resolve()))
import local_campaign as g

def game(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82: continue
        abc=data[data.index(b'\0',4)+1:]
        names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes: continue
        def code(owner,method):
            r=g.Reader(abc,bodies[classes[owner][method][1]][0])
            n=r.many(5)[-1]
            return abc[r.p:r.p+n]
        return names,code
    raise AssertionError("Missing game ABC")

oldnames,original=game('raw_assets/bmmClientCC.swf')
names,code=game(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert names[admin+26][2]=='localArenaFullCombat'
guard=b'\x60'+g.enc(admin)+b'\x46'+g.enc(admin+26)+b'\x00'

def destination(c,branch):
    return branch+4+int.from_bytes(c[branch+1:branch+4],'little',signed=True)

# No appended code/backward jumps. Exactly one predicate is replaced by
# a size-matched forward branch to the original native skip target. The
# cached class closure is inserted before native locals are initialized.
assert [names[admin+i][2] for i in range(27,31)]==[
    'localArenaSkipOpponentOverride','localArenaSkipDefenderFloor',
    'localArenaSkipDamageFloor','localArenaSkipForcedMove']
for owner,method,raw,predicate,extra in [
 ('BMScreenBattle','createMechBattleData','608e0a66d3890127148d0100',27,31),
 ('BMScreenBattle','setNewDataForDefender','60852b66ab36600a66e3910114060000',28,8),
 ('BMScreenBattle','fireLocallyCalculations','608e2b46b54300122b0000',29,54),
 ('BMComputerManager','executeTurn','d066a44566fb46240014230000',30,8),
]:
    base=original(owner,method);patched=code(owner,method);anchor=bytes.fromhex(raw)
    if method=='fireLocallyCalculations':
        # Existing pre-v65 build already replaces the tutorial RNG branch
        # predicate with false. Preserve that exact unrelated earlier edit.
        assert base[621:625]==bytes.fromhex('46b54300')
        base=base[:621]+bytes.fromhex('29260202')+base[625:]
    if method=='createMechBattleData':
        # The campaign team fix swaps only the receiver of the native wins
        # counter lookup, keeping the complete original switch and HP/chain
        # damage code intact. The helper is identical outside local teams.
        counter_read=bytes.fromhex('620966fb46631e')
        assert base.count(counter_read)==1 and oldnames[9083][2]=='winsVSComputer'
        replacement=b'\x62'+g.enc(extra)+counter_read[2:]
        assert len(replacement)==len(counter_read)
        base=base.replace(counter_read,replacement,1)
    assert base.count(anchor)==1
    pos=base.index(anchor);resume=pos+len(anchor)
    original_branch=resume-4;target=destination(base,original_branch)
    prefix=b'\x60'+g.enc(admin)+b'\x63'+g.enc(extra)
    assert patched[:2]==base[:2] and patched[2:2+len(prefix)]==prefix
    p=pos+len(prefix);r=resume+len(prefix)
    assert patched[2+len(prefix):p]==base[2:pos] and patched[r:]==base[resume:]
    check=b'\x62'+g.enc(extra)+b'\x46'+g.enc(admin+predicate)+b'\x00'
    assert patched[p:p+len(check)]==check
    assert patched[p+len(check):r-4]==b'\x02'*(len(anchor)-4-len(check))
    assert patched[r-4]==0x11 and destination(patched,r-4)==target+len(prefix)
    assert r<destination(patched,r-4) and len(patched)==len(base)+len(prefix)
    # False executes native training block; true takes original skip.
    # No verifier-sensitive jumps backward into unlabelled original code.

ui=Path('scripts/fix_admin_ui.py').read_text()
assert '|| Object(getDefinitionByName("net.battleMechsMulti.data.BattleTypeResolver")).isClanBoss;' in ui
assert 'LocalArenaMatch.fullCombat(dm) || dm.gameType!=2;' in ui
assert '|| !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();' in ui
assert 'LocalArenaMatch.fullCombat(dm) || dm.myProfile.winsVSComputer!=0;' in ui
getter=ui.split('public static function get winsVSComputer():uint',1)[1].split('public static function localArenaSkipOpponentOverride',1)[0]
for token in ['wins<5','dm.player1PlayerID==dm.LOCAL_PLAYER_ID','dm.battleType=="mission"',
              '!dm.raidData.isRaidInProgress()','!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()',
              'p.currentStoryID==1&&dm.battleMechsPerPlayer==2','p.currentStoryID==3&&dm.battleMechsPerPlayer==3',
              'p.currentStoryID==0&&p.level>4&&p.currentMissionSlot>2&&dm.battleMechsPerPlayer==1',
              'return 5;','return wins;']:
    assert token in getter
assert 'p.winsVSComputer=' not in getter
# Native AI pointer evidence: inside the preserved !userAutopilot path,
# opponentPlayerID is player1 and opponentProfile is its exact myProfile.
ai=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMComputerManager.as').read_text()
dm=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
assert 'this.opponentPlayerID = dataM.player1PlayerID;' in ai
assert 'this.opponentProfile = dataM["player" + this.opponentPlayerID + "Profile"];' in ai
assert 'return this["player" + this.player1PlayerID + "Profile"];' in dm

m=original('BMDataManager','getMapTotalStepsAndPlayerPositions')
patch=code('BMDataManager','getMapTotalStepsAndPlayerPositions')
arg=bytes.fromhex('2405746304')
assert patch[:2]==m[:2] and patch[2:2+len(guard)]==guard
branch=2+len(guard); target=destination(patch,branch)
assert patch[branch]==0x12 and patch[branch+4:target]==arg and patch[target:]==m[2:]
# Native death evaluation remains untouched.
assert code('BMScreenBattle','getPlayerLostID')==original('BMScreenBattle','getPlayerLostID')

match=Path('scripts/LocalArenaMatch.as').read_text()
arena=Path('scripts/LocalArena.as').read_text()
full=match[match.index('public static function fullCombat'):match.index('public static function get rankedResult')]
for token in ['(phase=="starting"||phase=="battle")','!raidPractice','dm.gameType==2',
              'dm.battleType=="regular"','dm.battleSubType=="mech"',
              'dm.player1PlayerID==dm.LOCAL_PLAYER_ID','dm.player2PlayerID==dm.LOCAL_OPPONENT_ID']:
    assert token in full
assert 'winsVSComputer' not in full
# Loss is a single settlement, no currency award; ghost practice does not
# modify ranked progress. Existing result/continue native seams are kept.
assert 'if(phase=="settled")return true;' in match
assert 'if(!LocalArena.settle(state,id,won?"win":"loss"))return true;' in match
assert 'coinAward=LocalArenaEconomy.award(state);' in match
assert 'coinAward=0;' in match
assert 'if(!LocalArena.settle(state,id,"cancel"))return true;' in match
assert 's.pending!=id' in arena and 's.pending=0;' in arena
assert 's.losses++;s.streak=Math.min(0,s.streak)-1;s.progress=Math.max(1,s.progress-1);' in arena
assert 'restore(dm.myProfile)' in match
print("Arena combat: 4 exact native training bypasses, original fallback branches, native regular map argument and idempotent loss route verified.")

# Native PvP HUD ranking and campaign-only button guard. No change of live
# dataM.gameType or persisted campaign speed preference.
def helper(n):
 q,=[i for i,v in names.items() if v[2]==n]
 return b'\x60'+g.enc(admin)+b'\x46'+g.enc(q)+b'\x00'
assert helper('localArenaHudType') in code('BMScreenBattleInterfaceTop','refreshLevelAndRank')
assert helper('localArenaHudListRank') in code('BMScreenBattleInterfaceTop','refreshLevelAndRank')
for n,early in [('isAutopilotAllowed',b'\x27\x48'),('setUserAutopilotOn',b'\x47'),('setGeneralSpeedRatioAsDouble',b'\x47')]:
 assert code('BMDataManager',n).startswith(b'\xd0\x30'+helper('localArenaFullCombat')+g.jump(len(early),0x12)+early)
assert 'opponent.ladderProgress=state.progress' not in match
assert 'LocalArenaLeague.select(state,dm,uint(state.sequence)+1)' in match
assert 'opponentProgress=uint(rival.progress);opponentSeed=uint(rival.seed)' in match
assert 'opponent.ladderProgress=opponentProgress' in match
assert 'ranked && opponentProgress>0 && fullCombat(dm)' in match
assert 'if(!rival)throw Error("Local rival record unavailable")' in match
league=Path('scripts/LocalArenaLeague.as').read_text()
assert 'validProgress(row.progress)' in league and 'n>=1&&n<=125' in league
assert 'opponent.indexOf("BOT: ")!=0' in league and 'NAMES.indexOf(match[1])>=0' in league
# Different persisted rival vs guest progress must not collapse to guest rank.
import json,zipfile
with zipfile.ZipFile('reports/capture.zip') as archive:
 table=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['rankPerLadderProgressList']
assert table[35]==16 and table[36]==15
rivals={'Raven':{'progress':36},'Atlas':{'progress':35}}
assert table[rivals['Raven']['progress']]!=table[rivals['Atlas']['progress']]

assert 'dm.setGeneralSpeedRatioAsNormal(false)' in match and 'top.btnOptions.visible=false' in match
print('Stock arena ranks under both avatars; no speed/autoplay/pause controls, campaign preferences intact.')
