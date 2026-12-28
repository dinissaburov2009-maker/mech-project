"""Mechanically translate LocalNews lifecycle and verify scoped native opcodes.
Mock renderer and guest flush only; Android entrypoint still to be tested."""
from pathlib import Path
import re,sys,subprocess,tempfile
s=Path('scripts/LocalNews.as').read_text();p=Path('scripts/fix_admin_ui.py').read_text()
assert 'h.setNews(entries(lang),null)' in s and 'h.newsDisplayed();h.resetNewsDisplayedThisSession();' in s
assert 'imageUrl:"",newsPageLink:""' in s and 'sticky:0,category:0,clickTarget:0,clickTargetItemID:0' in s
assert '[WEEKLY]' not in s and 'https://' not in s
assert 'root[KEY]={version:1,seen:RELEASE}' in s and 'dm.myProfile.lastNewsID=RELEASE;' in s
assert 'if(!screen||shownScreen!==screen)return;' in s
assert 'String(screen.txtNews.text).indexOf(title)<0' in s
assert 'if(!guest(dm))return true' in s and 'if(!postTutorial(dm))return false' in s
assert 'saveGuestData' not in s and 'addPlayerItem' not in s and 'p.tokens' not in s
def fn(n):
 m=re.search(r'(?:public|private|internal) static function '+n+r'\(',s);assert m,n
 start=m.start();j=s.index('{',m.end());k=j+1;depth=1;quote=None
 while depth:
  c=s[k]
  if quote:
   if c=='\\':k+=2;continue
   if c==quote:quote=None
  elif s.startswith('//',k):
   k=s.find('\n',k);continue
  elif c in '"\'':quote=c
  elif c=='{':depth+=1
  elif c=='}':depth-=1
  k+=1
 return s[start:k]
def js(t):
 t=re.sub(r'//[^\n]*','',t)
 t=re.sub(r'(?:public|private|internal) static function ','function ',t)
 t=re.sub(r'\b(\w+):(?:String|Number|Boolean|Object|Array|int|uint|void|\*)(?=[,)=;{]| in )',r'\1',t)
 t=re.sub(r'\)\s*:(?:Boolean|Number|Object|Array|void|int|uint|String|\*)\s*\{','){',t)
 t=re.sub(r'catch\((\w+):Error\)',r'catch(\1)',t)
 t=re.sub(r'\b([\w.]+) is Number',r'(typeof \1==="number")',t)
 return t
code=r'''
const A=require("node:assert/strict");let assertions=0;
function eq(a,b){A.deepStrictEqual(a,b);assertions++}
const int=x=>Number(x)|0,uint=x=>Number(x)>>>0;
const KEY="mechLocalNews",PKG="",RELEASE=1798429330,DURATION=315360000;
let seededProfile,seededHandler,seededLanguage=-1,shownScreen,shownProfile,title="";
let dm,fail=0,flushes=0,persisted;
function trace(){}
function getDefinitionByName(k){return k==="BMDataManager"?{getInstance(){return dm}}:{gi(){return {isTutorialActive(){return dm.tutorial}}}}}
'''
code+='\n'.join(js(fn(n)) for n in ('data','guest','postTutorial','seen','entries','prepare','rendered','closed'))
code+=r'''
function fixture(root={},opts={}){
 seededHandler=seededProfile=shownScreen=shownProfile=null;seededLanguage=-1;fail=0;flushes=0;persisted=structuredClone(root);
 const p={lastNewsID:999,gold:5000,tokens:130,XP:215};
 const d={LOCAL_PLAYER_ID:3,ONLINE_PLAYER_ID:1,player1PlayerID:opts.online?1:3,gameType:opts.online?3:2,languageID:opts.lang??3, tutorial:!!opts.tutorial, currentTime:opts.time??RELEASE+60,myProfile:p,
  guestSharedObject:{data:root,flush(){flushes++;if(fail-->0)return "pending";persisted=structuredClone(root);return "flushed"}}};
 const h={seeds:0,sticky:[],regular:[],newFlag:false,newsDisplayed(){this.newFlag=false},resetNewsDisplayedThisSession(){},
  setNews(rows,sale){eq(sale,null);this.seeds++;this.regular=rows.filter(r=>r.startDate<=d.currentTime&&r.startDate+r.duration>=d.currentTime);this.newFlag=this.regular.some(r=>r.startDate>p.lastNewsID);},
  hasNews(){return this.regular.length>0}};
 d.newsHandler=h;dm=d;return {p,d,h,root};
}
function screen(f){return {visible:true,txtNews:{text:f.h.regular[0].newsTitle+"\n"+f.h.regular[0].newsText}}}
let f=fixture({profile:{gold:5000,tokens:130},items:[{id:1}]});
const before=structuredClone(f.root),profile=structuredClone(f.p);
eq(prepare(f.d),true);eq(f.h.seeds,1);eq(f.h.newFlag,true);eq(f.root,before);eq(flushes,0);
const r=f.h.regular[0];eq(r.newsID,111);eq(r.startDate,RELEASE);eq(r.sticky,0);eq(r.category,0);
eq(r.imageUrl,"");eq(r.newsPageLink,"");eq(r.clickTarget,0);eq(r.clickTargetItemID,0);
let visible=screen(f),wrong={visible:true,txtNews:{text:"other"}};
closed(visible);eq(f.root,before);rendered(wrong);closed(wrong);eq(f.root,before);
rendered({...visible,visible:false});closed(visible);eq(f.root,before);
rendered(visible);closed(wrong);eq(f.root,before);closed(visible);
eq(f.root,{...before,mechLocalNews:{version:1,seen:RELEASE}});eq(persisted,f.root);eq(flushes,1);
eq(f.p,{...profile,lastNewsID:RELEASE});closed(visible);eq(flushes,1);
eq(prepare(f.d),true);eq(f.h.seeds,1);eq(f.h.regular.length,1);
f=fixture(structuredClone(persisted),{lang:1});eq(prepare(f.d),true);eq(f.h.newFlag,false);eq(f.h.regular.length,1);
eq(f.h.regular[0].newsTitle,"v111 — Local update");visible=screen(f);rendered(visible);closed(visible);eq(flushes,0);
f=fixture({items:[1]});eq(prepare(f.d),true);visible=screen(f);rendered(visible);
fail=1;closed(visible);eq(f.root,{items:[1]});eq(persisted,f.root);eq(f.p.lastNewsID,0);
eq(prepare(f.d),true);eq(f.h.seeds,2);eq(f.h.newFlag,true);visible=screen(f);rendered(visible);closed(visible);eq(f.root[KEY].seen,RELEASE);
f=fixture({}, {tutorial:true});eq(prepare(f.d),false);eq(f.h.seeds,0);eq(flushes,0);
f=fixture({}, {online:true});eq(prepare(f.d),true);eq(f.h.seeds,0);eq(flushes,0);
f=fixture({mechLocalNews:{version:1,seen:"bad"}});eq(prepare(f.d),false);eq(f.h.seeds,0);eq(flushes,0);
f=fixture({}, {time:RELEASE-1});eq(prepare(f.d),false);f.d.currentTime=RELEASE+60;eq(prepare(f.d),true);
f=fixture();eq(prepare(f.d),true);visible=screen(f);rendered(visible);
const changed=fixture({profile:{gold:2}});closed(visible);eq(changed.root,{profile:{gold:2}});eq(flushes,0);
console.log("PASS",assertions,"actual-source translated news lifecycle checks (synthetic mocks, no AIR)");
'''
with tempfile.TemporaryDirectory() as d:
 q=Path(d)/'news.js';q.write_text(code);subprocess.run(['node',str(q)],check=True)
if len(sys.argv)>1:
 sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
 def methods(path):
  for tag,_,b in g.read_swf(path)[2]:
   if tag!=82:continue
   abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
   if 'BMNewsHandler' not in classes:continue
   def code(c,n):
    st,e,h=bodies[classes[c][n][1]];r=g.Reader(abc,st);r.many(4);size=r.u();return h,abc[r.p:r.p+size]
   return names,code
  raise AssertionError('missing native news ABC')
 _,old=methods('raw_assets/bmmClientCC.swf');names,new=methods(sys.argv[1])
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 by=lambda n:next(i for i,v in names.items() if v[2]==n)
 helper=lambda n:b'\x60'+g.enc(admin)+b'\x46'+g.enc(by(n))+b'\x00'
 route=lambda op:b'\x60'+g.enc(admin)+bytes([0x24,op])+b'\xd0\x4f'+g.enc(admin+2)+b'\x02'
 for c,n,prefix in [('BMScreenTransitionsManager','openCommunityNews',helper('localNewsPrepare')+g.jump(1,0x11)+b'\x47'),
     ('BMNewsHandler','getNews',helper('localNewsGuest')+g.jump(11,0x12)+bytes.fromhex('d066bd4bd066be4b560248')),
     ('BMNewsHandler','hasNewNews',helper('localNewsGuest')+g.jump(2,0x12)+b'\x27\x48'),
     ('BMScreenNews','removeMe',route(126))]:
  b=old(c,n)[1];assert new(c,n)[1]==b[:2]+prefix+b[2:],(c,n)
 b=old('BMNewsHandler','setNews')[1];h,n=new('BMNewsHandler','setNews')
 pre=b'\x60'+g.enc(admin)+b'\x63'+g.enc(6)
 new_read=b'\x62'+g.enc(6)+b'\x66'+g.enc(by('localNewsProfileID'))
 assert h[1]==7 and n==b[:2]+pre+b[2:].replace(bytes.fromhex('60852b669538'),new_read,1)
 b=old('BMScreenNews','refreshScreen')[1];assert new('BMScreenNews','refreshScreen')[1]==b[:-1]+route(125)+b'\x47'
 for c,n in [('BMScreenExtraOptions','newsClicked'),('BMScreenTransitionsManager','openCommunityNewsSub'),('BMScreenNews','refreshNews'),('BMScreenNews','nextClicked'),('BMScreenNews','previousClicked'),('BMScreenNews','backClicked'),('BMScreenNews','mouseHitAreaClickedSub')]:
  assert new(c,n)[1]==old(c,n)[1],(c,n)
 print('PASS: exact compiled native News gate, guest-only profile receiver, no-server read path, native pagination/render preserved')
