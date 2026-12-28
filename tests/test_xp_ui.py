#!/usr/bin/env python3
"""Read native compiled bytes, verify one-method scope, execute ratio bytecode."""
import sys,json,math,hashlib
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fix_xp_ui as fx
import local_campaign as g

def game(path):
    ver,head,tags=g.read_swf(str(path))
    found=[]
    for i,(tag,whole,data) in enumerate(tags):
        if tag==82:
            at=data.index(b'\0',4)+1;abc=data[at:]
            if fx.METHOD in g.parse(abc)[1]:found.append((i,at,abc))
    assert len(found)==1
    return ver,head,tags,*found[0]

path=sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf'
ver,head,tags,index,abc_offset,abc=game(path)
_,_,_,_,_,raw=game('raw_assets/bmmClientCC.swf')
names,s,e,h,native,rest=fx.method(abc,fx.METHOD,'refreshXPBar')
_,_,_,orig_h,orig,orig_rest=fx.method(raw,fx.METHOD,'refreshXPBar')
assert orig_rest==rest==b'\0' and h==orig_h
at=orig.index(fx.ORIGINAL);expected=fx.block(names)
wanted=g.extend_at(orig[:at]+b'\x02'*len(fx.ORIGINAL)+orig[at+len(fx.ORIGINAL):],at,at+len(fx.ORIGINAL),expected,before=True)
assert native==wanted
assert native[:at]==orig[:at] and native[at+len(fx.ORIGINAL):len(orig)]==orig[at+len(fx.ORIGINAL):]
# Execute bytes read from the compiled transformed SWF, not a second model
# of the replacement formula. AVM2 operands limited to the injected block.
program=native[len(orig):len(orig)+len(expected)]
assert program==expected

def execute(current,base,limit):
    props={15115:base,15116:limit,15120:current}; local=math.nan; stack=[]; pc=0; steps=0
    def read_u30():
        nonlocal pc
        r=g.Reader(program,pc);n=r.u();pc=r.p;return n
    def pop():return stack.pop()
    while pc<len(program):
        steps+=1;assert steps<100
        op=program[pc];pc+=1
        if op==0xd0:stack.append(props)
        elif op==0xd1:stack.append(local)
        elif op==0xd5:local=pop()
        elif op==0x66:idx=read_u30();stack.append(pop()[idx])
        elif op==0x60:idx=read_u30();assert idx==19289;stack.append('Math')
        elif op==0x24:n=int.from_bytes(program[pc:pc+1],'little',signed=True);pc+=1;stack.append(n)
        elif op==0x75:stack.append(float(pop()))
        elif op==0xa1:b,a=pop(),pop();stack.append(a-b)
        elif op==0xa3:b,a=pop(),pop();stack.append(a/b)
        elif op==0x46:
            idx=read_u30();n=read_u30();assert n==2
            b,a,obj=pop(),pop(),pop();assert obj=='Math'
            assert idx in (671,672);stack.append(min(a,b) if idx==671 else max(a,b))
        elif op in (0x10,0x14,0x15,0x17):
            displacement=int.from_bytes(program[pc:pc+3],'little',signed=True);pc+=3
            if op==0x10:take=True
            else:
                b,a=pop(),pop()
                take={0x14:a!=b,0x15:a<b,0x17:a>b}[op]
            if take:pc+=displacement
            assert 0<=pc<=len(program)
        else:raise AssertionError(hex(op))
        assert len(stack)<=h[0]
    assert not stack and math.isfinite(local) and 0<=local<=1
    return local

count=0
levels=json.load(open('original_server_data.json',encoding='utf-8-sig'))['experience'];xp={int(k):float(v) for k,v in levels.items()}
for level in range(1,250):
    b,m=xp[level],xp[level+1];span=m-b;assert span>0
    for cur in [b-span-1,b-1,b,b+1,b+span/10,b+span/2,m-1,m,m+1,m+span,2*m+span]:
        v=execute(cur,b,m);assert v==min(1,max(0,(cur-b)/span)),(level,cur,v);count+=1
    # Native pre-rebase animation: GP from prior XP and true XP not altered;
    # test every frame for representative native XP award sizes.
    for gain in [25,100,200,350,400,1200,2400,4600]:
        old=m-1;new=old+gain;step=math.ceil(gain/60);cur=old
        while cur<new:
            cur=min(cur+step,new);v=execute(cur,b,m)
            assert v==min(1,max(0,(cur-b)/span));count+=1
assert execute(503,200,500)==1  # prior native text 101.0%
assert execute(300000000,300000000,300000000)==1 # prior exact L250 NaN
assert execute(299999999,300000000,300000000)==0
assert execute(1,10,5)==0
for current in (math.nan,math.inf,-math.inf,0,1e308,-1e308):
    for base in (math.nan,math.inf,-math.inf,0,1e308,-1e308):
        for limit in (math.nan,math.inf,-math.inf,0,1e308,-1e308):
            v=execute(current,base,limit);assert math.isfinite(v) and 0<=v<=1;count+=1
# Entire pre-guard SWF diff: one native method only; unchanged header, tag
# order, all non-game tags, all other game ABC bytes by reversing scoped body.
if len(sys.argv)>2:
    ver0,head0,tags0,index0,off0,abc0=game(sys.argv[2]);assert (ver,head,index,abc_offset)==(ver0,head0,index0,off0)
    assert len(tags)==len(tags0) and all(t0==t for i,(t,t0) in enumerate(zip(tags,tags0)) if i!=index)
    _,s0,e0,h0,c0,r0=fx.method(abc0,fx.METHOD,'refreshXPBar')
    assert c0==orig and h0==h and r0==rest
    assert abc[:s]+abc0[s0:e0]+abc[e:]==abc0
    print('Exact binary scope excluding changed native method: all other ABC bytes/tags identical.')
print(f'PASS {count} executed injected-bytecode cases; 101.0% and exact L250 NaN reproduced in old expression, corrected to 100%; native reward/XP code unchanged.')
print('SWF SHA256',hashlib.sha256(Path(path).read_bytes()).hexdigest())
