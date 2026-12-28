"""Independent 5000-roster source mirror, visible count vs native row cap.
No APK, native renderer or live matchmaking is exercised by this test.
"""
from collections import Counter
from pathlib import Path
import json, math, re, sys, zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import offline_arena_bots as bots
from offline_catalog import catalog
league=(ROOT/'scripts/LocalArenaLeague.as').read_text()
lobby=(ROOT/'scripts/LocalArena.as').read_text()
match=(ROOT/'scripts/LocalArenaMatch.as').read_text()
replay=(ROOT/'scripts/LocalArenaReplay.as').read_text()
arr=lambda name:json.loads(re.search(rf'{name}:Array=(\[[^]]+\]);',league).group(1))
const=lambda name:int(re.search(rf'{name}:int=(\d+);',league).group(1))
a,b=arr('HANDLE_A'),arr('HANDLE_B'); counts=arr('VIRTUAL_COUNTS'); old=arr('NAMES')
FIRST,VIRTUAL,TOTAL=(const(x) for x in ('FIRST_VIRTUAL','VIRTUAL_COUNT','BOT_COUNT'))
assert FIRST==158 and VIRTUAL==4842 and TOTAL==5000 and sum(counts)==VIRTUAL
assert FIRST+VIRTUAL==TOTAL and math.gcd(97,VIRTUAL)==1 and (97*4243)%VIRTUAL==1
assert len(a)*len(b)>=VIRTUAL
with zipfile.ZipFile(ROOT/'reports/capture.zip') as z:
    table=json.loads(z.read('original_capture_clean.json'))['initial']['general']['rankPerLadderProgressList']
assert len(table)==126 and table[1]==25 and table[125]==1
bounds={r:[p for p in range(1,126) if table[p]==r] for r in range(1,26)}
def key(seed):
    n=((seed-FIRST)*97)%VIRTUAL; left,right=a[n//len(b)],b[n%len(b)]; style=n%4
    if style in (0,2):left=left[0].upper()+left[1:]
    if style in (2,3):right=right[0].upper()+right[1:]
    return left+('_' if style<2 else '-')+right
def seed_of(name):
    x,y=re.split('[-_]',name.lower()); n=a.index(x)*len(b)+b.index(y)
    seed=FIRST+(n*4243)%VIRTUAL
    return seed if n<VIRTUAL and key(seed)==name else -1
def rows(own=1):
    R={name:(i,max(1,min(125,own+2*(i-3)))) for i,name in enumerate(old)}
    for rank in range(1,26):
        lo,hi=bounds[rank][0],bounds[rank][-1]
        for j in range(6):
            serial=(rank-1)*6+j+1; name=f'{old[(serial-1)%len(old)]}-A{serial:03d}'
            R[name]=(len(old)+serial-1,lo+math.floor((hi-lo)*j/5+.5))
    seed=FIRST
    for rank,count in enumerate(counts,1):
        lo,hi=bounds[rank][0],bounds[rank][-1]
        for i in range(count):
            name=key(seed); assert seed_of(name)==seed and name not in R
            R[name]=(seed,lo+(seed*13+17)%(hi-lo+1)); seed+=1
    assert seed==TOTAL and len(R)==TOTAL and len({x.lower() for x in R})==TOTAL
    assert len({seed for seed,p in R.values()})==TOTAL
    return R
def pool(R,rank,last=None):
    candidates=sorted(name for name,(seed,p) in R.items() if table[p]==rank)
    assert candidates
    if len(candidates)>1 and last in candidates:candidates.remove(last)
    return candidates
def pick(R,rank,sequence,last=None):
    P=pool(R,rank,last)
    return P[(sequence*104729+rank*15485863)%len(P)]
R=rows(); dist=Counter(table[p] for _,p in R.values())
assert sum(dist.values())==5000 and sum(v for r,v in dist.items() if r<=5)==250
assert sum(v for r,v in dist.items() if 6<=r<=15)==1850 and sum(v for r,v in dist.items() if r>=16)==2900
# Legacy migration can position the eight old identities around any original
# rank. No renaming or seed change, no duplicate on materialization.
for own in (1,5,36,64,91,125):
    X=rows(own)
    assert set(X)==set(R) and all(X[n][0]==R[n][0] for n in X)
    assert all(X[n]==R[n] for n in X if n not in old)
# Early matches distributed across the original same-rank cohort;
# no immediate repeated rival and no bias to adjacent alphabetical handles.
min_unique=1000
for rank in range(1,26):
    P=pool(R,rank); last=None; sample=[]
    for sequence in range(1,101):
        n=pick(R,rank,sequence,last)
        assert n!=last and table[R[n][1]]==rank
        sample.append(n);last=n
    min_unique=min(min_unique,len(set(sample)))
    assert len(set(sample))>=min(15,len(P)),(rank,len(set(sample)),len(P))
    first=[P.index(n) for n in sample[:min(12,len(P))]]
    assert max(first)-min(first)>=len(P)//2
# Ensure every initial identity's three slots have a genuine rank-appropriate
# exact imported profile, no fallback needed; source math mirrors native caps.
profiles=bots.profiles();db,_=bots.records()
def caps(r):
    if r>=21:return [20+(25-r)*7,30+(25-r)*7,1+(25-r)*3]
    if r>=16:return [55+(20-r)*6,70+(20-r)*7,20+(20-r)*5]
    if r>=11:return [85+(15-r)*6,105+(15-r)*6,45+(15-r)*6]
    if r>=6:return [115+(10-r)*6,135+(10-r)*3,75+(10-r)*7]
    return [145+(5-r)*4,151,110+(5-r)*5]
checks=0
for name,(seed,p) in R.items():
    rank=table[p]; limit=caps(rank)
    for slot in (1,2,3):
        budget=limit[0]-((seed+slot-1)%3) if rank<=5 else math.floor(limit[2]+(limit[0]-limit[2])*(.35+.10*((seed+slot-1)%7))+.5)
        who=(seed+slot-1)%6
        suitable=[row for row in profiles[who] if row[0]<=budget and row[1]<=limit[1] and row[2]<=1000]
        assert suitable and suitable[-1][0]<=limit[0],(rank,name,slot)
        assert bots.review(suitable[-1][3],bots.ARCHETYPES[who][1])==suitable[-1]
        checks+=1
# Real overall placement is computed on all 5000 rows; instantiate only
# the first 50 + a rank-local window of at most 51 around YOU.
placements=[]
for own in (1,35,36,64,91,125):
    ordered=sorted([(n,p) for n,(_,p) in R.items()]+[('YOU',own)],key=lambda x:(-x[1],('BOT: '+x[0]) if x[0]!='YOU' else x[0]))
    index=next(i for i,row in enumerate(ordered) if row[0]=='YOU')
    view=[(i+1,n) for i,(n,_) in enumerate(ordered) if i<50 or abs(i-index)<=25]
    assert len(view)<=101 and (index+1,'YOU') in view and [x[0] for x in view]==sorted(x[0] for x in view)
    placements.append((own,index+1,len(view)))
# Display-only edits retain BOT: keys in settlement/history/profile lookup.
assert 'name.indexOf("BOT: ")==0?name.substr(5):name' in league
assert 'item.playerName=row.local?row.nick:displayNick(row.nick)' in league
assert 'displayNick(r.nick)+"<BR>Rank "' in league
assert 'opponent.playerName=ranked?LocalArenaLeague.displayNick(botName):botName' in match
assert '.opponent=botName;' in match and 'LocalArenaLeague.record(state,botName,won,teamCount);' in match
assert 'LocalArenaLeague.displayNick(String(h.opponent))' in lobby
assert 'o.playerName2=LocalArenaLeague.displayNick(r.name2)' in replay
assert 'LocalArenaLeague.refreshPopulationLobby(screen,dm,state,true)' in lobby and '"RIVALS: "+pop.count' in league
assert '" / READY: "+pop.ready' in league
assert 'field.textWidth>field.width-6' in league and 'Number(fmt.size)>9' in league
assert '[field],"",screen' in league
assert 'item.isOnline=false' in league and 'if(i>=50&&Math.abs(i-own)>25)continue;' in league
assert 'Number(sequence)*104729+Number(ownRank)*15485863' in league
print(f'5000 unique reserve catalog identities (not active profile count), rank bands {250}/{1850}/{2900}, {checks} exact initial slots, 25 rank cohorts × 100 selections, min unique {min_unique}, sparse global placements {placements}; names projected for display only.')
