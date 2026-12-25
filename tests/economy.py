"""Run from repo root: python3 tests/economy.py. Execute emitted economy
instructions with a fake clock and UI. No Ruffle, player profile or network."""
import operator
import sys
from pathlib import Path
sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game

for tag, _, data in game.read_swf(game.OUT_SWF)[2]:
    if tag != 82:
        continue
    abc = data[data.index(b'\0',4)+1:]
    names, classes, bodies = game.parse(abc)
    if game.D in classes:
        break
strings = {i:s for s,i in game.string_ids(abc).items()}

def code(cls, method):
    reader = game.Reader(abc, bodies[classes[cls][method][1]][0])
    size = reader.many(5)[-1]
    return abc[reader.p:reader.p+size]

# Only the instructions in the local economy blocks are supported.
def run(buf, args=None):
    reg = {0:screen, **(args or {})}
    stack = []
    pop = stack.pop
    r = game.Reader(buf)
    def take(count):
        return [pop() for _ in range(count)][::-1]
    def prop():
        return names[r.u()][2]
    while r.p < len(buf):
        op = r.byte()
        if op == 0x02: continue
        if op == 0x20: stack.append(None); continue
        if op == 0x65: stack.append(scopes[r.byte()]); continue
        if op == 0x6c: stack.append(pop()[r.u()]); continue
        if op == 0x30: pop()
        elif op == 0x47: break
        elif op == 0x48: return pop()
        elif op == 0x25: stack.append(r.u())
        elif op == 0x26: stack.append(True)
        elif op == 0x2c: stack.append(strings[r.u()])
        elif op == 0x74: stack.append(int(pop()) % (1<<32))
        elif 0xd0 <= op <= 0xd3: stack.append(reg[op-0xd0])
        elif 0xd4 <= op <= 0xd7: reg[op-0xd4] = pop()
        elif op == 0x62: stack.append(reg[r.u()])
        elif op == 0x63: reg[r.u()] = pop()
        elif op == 0x60: stack.append(scope[prop()])
        elif op == 0x66: stack.append(pop()[prop()])
        elif op in (0x61,0x68):
            value = pop()
            pop()[prop()] = value
        elif op == 0x5d: stack.append(prop())
        elif op == 0x4a:
            key = prop()
            values = take(r.u())
            assert pop() == key
            stack.append({'getTime':lambda: clock*1000} if key=='Date' else values[0])
        elif op in (0x46,0x4f):
            name = prop()
            values = take(r.u())
            result = pop()[name](*values)
            if op == 0x46: stack.append(result)
        elif op == 0x55:
            v = take(2*r.u())
            stack.append(dict(zip(v[::2],v[1::2])))
        elif op == 0x56: stack.append(take(r.u()))
        elif 0xa0 <= op <= 0xa4:
            stack.append([operator.add,operator.sub,operator.mul,operator.truediv,operator.mod][op-0xa0](*take(2)))
        elif 0x10 <= op <= 0x18:
            delta = int.from_bytes(buf[r.p:r.p+3],'little',signed=True)
            r.p += 3
            if op == 0x10: test = True
            elif op <= 0x12: test = bool(pop()) == (op==0x11)
            else: test = [operator.eq,operator.ne,operator.lt,operator.le,operator.gt,operator.ge][op-0x13](*take(2))
            if test: r.p += delta
        else: raise AssertionError((r.p-1,hex(op)))
    assert not stack
    return reg

FULL = game.CAPACITY
assert (FULL,game.REGEN_SECONDS,game.REFILL_PRICE)==(55,300,30)
mission = game.economy['campaignMissionsData']['0']['10118']
SPENT = sum(row['battleCreditsCost'] for row in mission)
def lookup(field,story=0,location=10118,mode=None):
    if mode is None:
        mode = player['currentMissionMode']
    row = game.economy['campaignMissionsData'][str(story)][str(location)][mode]
    # Stub only the AS3 lookup; exercise emitted preview, debit and payment code.
    return [row['battleCreditsCost'],row['min']['gold'],row['max']['gold'],row['min']['xp'],
            row['firstClearRewardTokens'],row['min']['gold']][field]
clock = 100000
events = []
def set_energy(value):
    player['battleCredits'] = value
screen = dict(setBattleCredits=set_energy, removeMe=lambda:None, storyID=0,
              notEnoughBattleCredits=lambda:events.append('denied'))
player = dict(battleCredits=FULL,tokens=19,getCurrentMissionProgress=lambda story:progress)
dm = dict(myProfile=player,lastBattleCreditAddon=0,battleCreditsManager=screen,
          player1PlayerID=1,LOCAL_PLAYER_ID=1,
          battleCreditsFillTokensCost=game.REFILL_PRICE,saveGuestData=lambda reason:events.append('save'),
          singlePlayerM={'shouldUserBeExposedToBattleCredits':lambda:unlocked})
team_calls=[]
def local_base(op, owner):
    # Model only the emitted AS3 dispatch boundary. Actual 2v2/3v3
    # transaction belongs to LocalCampaignTeam and is verified separately.
    assert op in (73,74,75)
    assert owner is (screen if op==73 else dm)
    team_calls.append(op)
scope = dict(dataM=dm,MechAdmin=dict(campaignValue=lookup,localBase=local_base),BMSinglePlayerManager=dict(MAP_PROGRESS_COMPLETE='v',MAP_PROGRESS_IN_PROGRESS='c'))
tick = code('BMBattleCreditsManager','battleCreditsTimerHandler')
refill = code('BMScreenFillBattleCredits','onRefillButtonHit')
entry = code('BMScreenMissionWorldMap','enterMission')
# The production 2v2/3v3 guest branch prepends bytecode to this method.
# Locate the exact native 1v1 fuel guard by its receiver/call, not its old
# absolute offset; exercise both real routing and unchanged debit instructions.
enc=game.enc
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
for i,n in ((5509,'dataM'),(6907,'singlePlayerM'),(1199,'shouldUserBeExposedToBattleCredits'),(410,'storyID'),(6946,'player1PlayerID'),(7187,'LOCAL_PLAYER_ID')):
    assert names[i][2]==n
read=lambda i:b'\x66'+enc(i)
num=lambda n:b'\x25'+enc(n)
manager=b'\x60'+enc(5509)
handled=b'\x60'+enc(admin)+num(73)+b'\xd0\x4f'+enc(admin+2)+b'\x02\x47'
second=b'\xd0'+read(410)+num(3)+game.jump(len(handled),0x14)
stories=b'\xd0'+read(410)+num(1)+game.jump(len(second),0x13)+second+handled
prefix=b'\xd0\x30'+manager+read(6946)+manager+read(7187)+game.jump(len(stories),0x14)+stories
assert entry.startswith(prefix)
fuel_start=manager+read(6907)+b'\x46'+enc(1199)+b'\x00'
assert entry.count(fuel_start)==1
first=entry.index(fuel_start); last=entry.index(bytes.fromhex('60 85 2b 66 ab 36'),first)
assert first>len(prefix) and last>first
entry=prefix+entry[first:last]
# In a team story the actual transaction is delegated once, before the
# ordinary 1v1 guard. Ensure the emitted route does not double-debit fuel.
for story in (1,3):
    screen['storyID']=story
    run(entry)
    assert player['battleCredits']==FULL
assert team_calls==[73,73]
screen['storyID']=0
run(tick)
assert dm['lastBattleCreditAddon']==clock
unlocked = False
player['currentMissionMode'] = 0
run(entry)
assert player['battleCredits']==FULL
unlocked = True
for mode in range(3):
    player['currentMissionMode'] = mode
    display = run(code(game.R,'getMissionBattleCreditsCost'),{1:0,2:10118,3:mode})
    assert display == mission[mode]["battleCreditsCost"]
    balance = player['battleCredits']
    run(entry)
    assert player['battleCredits']==balance-display
    rewards = run(code(game.R,'getMissionRewards'),{1:0,2:10118,3:mode})
    block = code(game.M,'missionCompletedHandler')[732:1015]
    progress = 'v'
    run(block)
    assert screen['_missionCompletedGotRewardsData']
    for progress,bonus in [('c',mission[mode]['firstClearRewardTokens']),('r',0)]:
        result = run(block[:block.index(bytes.fromhex('60 85 2b 66 f2 38 2a 63 0c'))])
        amounts = {i['type']:i['amount'] for i in result[2]}
        assert amounts == {'gold':mission[mode]['min']['gold'],'xp':mission[mode]['min']['xp'],'tokens':bonus}
        assert rewards['min']==dict(gold=amounts['gold'],xp=result[4])
        assert rewards['max']==dict(gold=mission[mode]['max']['gold'],xp=result[4])
clock += 299
run(tick)
assert player['battleCredits']==FULL-SPENT and screen['_secondsLeftForBattleCreditAddon']==1
clock += 302
run(tick)
run(tick)
assert player['battleCredits']==FULL-SPENT+2 and screen['_secondsLeftForBattleCreditAddon']==299
clock += 86400
run(tick)
assert player['battleCredits']==FULL
player['battleCredits']=1
run(entry)
run(refill)
assert events==['denied'] and player['tokens']==19 and player['battleCredits']==1
player['tokens']=45
run(refill)
run(refill)
assert events==['denied','save'] and player['tokens']==15 and player['battleCredits']==FULL

# Execute the actual mission stats handoff and the extra SharedObject fields.
for mode in range(3):
    player.update(currentMissionMode=mode,updateMissionData=lambda obj:player.update(obj))
    z = code(game.D,'createMissionLocally')
    run(z[z.rindex(bytes.fromhex('62 0f 62 04 66 b7 48')):],{3:7,4:player,15:{}})
    assert player['mode']==mode and player['themeID']==7

def extension(method, pos):
    z = code(game.D,method)
    assert z[pos]==0x10 and z[pos+4]==9 and z[-4]==0x10
    return z[pos+4+int.from_bytes(z[pos+1:pos+4],'little'):-4]

player.update(XP=510,lastGoldGained=1800,lastXPGained=75,totalGoldGained=100,totalXPGained=435)
dm.update(getLevelForXp=lambda xp:4 if xp>=500 else 3)
run(extension('missionCompletedSuccess',496),{0:dm})
assert (player['level'],player['totalGoldGained'],player['totalXPGained'])==(4,1900,510)
stored = {}
scopes = {1:{4:player}}
dm['guestSharedObject'] = {'data':{'profile':stored}}
story_maps={'mapProgressHard':['v'],'mapProgressInsane':['c'],
            'mapProgress1Normal':['v','c'],'mapProgress1Hard':['v','r'],'mapProgress1Insane':['c'],
            'mapProgress3Normal':['v'],'mapProgress3Hard':['r'],'mapProgress3Insane':[]}
player.update(currentMissionSlot=5, currentStoryID=0, missionsCompleted=7, mission_xp=15, **story_maps)
run(extension('saveGuestData',1464),{0:dm})
for progress in ['c','v']:
    restored = dict(XP=510,tokens=25,missionID=6,
                    setCurrentMissionSlot=lambda slot: restored.update(slot=slot),
                    setCurrentMissionMode=lambda mode: restored.update(mode=mode),
                    getCurrentMissionProgress=lambda story:progress,
                    clearMissionData=lambda: restored.update(missionID=0))
    run(extension('loadSharedObjectGuestData',1017),{0:dm,2:restored,3:stored})
    assert restored['missionID']==(6 if progress=='c' else 0)
    assert restored['mode']==restored['mission_mode']==2 and restored['slot']==5
    assert all(restored[key]==value for key,value in story_maps.items())
    assert restored['missionsCompleted']==7 and restored['mission_xp']==15
assert team_calls==[73,73,74,75,75]
print('OK: native story routing, entry, rewards, replay, energy, refill, levels, all story maps and save round trip')
