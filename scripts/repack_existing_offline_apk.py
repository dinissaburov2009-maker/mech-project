"""Repack owner-authorized APK, preserving every non-signature payload except game SWF + 3 manifest values."""
import sys,struct,zipfile,uuid,hashlib,re
from pathlib import Path
src,swf,out,build=sys.argv[1:]; build=int(build)
S=Path(swf).read_bytes()
def u16(b,p): return struct.unpack_from('<H',b,p)[0]
def u32(b,p): return struct.unpack_from('<I',b,p)[0]
def patch_axml(raw):
 b=bytearray(raw);pos=8;strings=None;changed=0
 while pos<len(b):
  kind,hs,size=struct.unpack_from('<HHI',b,pos)
  assert size>=hs>=8 and pos+size<=len(b)
  if kind==1:
   n,_,flags,so,_=struct.unpack_from('<5I',b,pos+8); utf8=bool(flags & 0x100)
   offsets=[u32(b,pos+hs+4*i) for i in range(n)]
   strings=[]
   def length(p):
    if utf8:
     v=b[p]; return ((v&127)<<8|b[p+1],2) if v&128 else (v,1)
    v=u16(b,p);return (((v&32767)<<16)|u16(b,p+2),4) if v&32768 else (v,2)
   for o in offsets:
    p=pos+so+o; chars,k=length(p);p+=k
    if utf8:nbytes,k=length(p);p+=k;enc='utf-8'
    else:nbytes=2*chars;enc='utf-16le'
    strings.append((bytes(b[p:p+nbytes]).decode(enc),p,nbytes,enc))
  if kind==0x0102:
   name=strings[u32(b,pos+20)][0]
   attr_start,attr_size,attr_count=struct.unpack_from('<HHH',b,pos+24)
   attrs={}
   for j in range(attr_count):
    q=pos+16+attr_start+j*attr_size
    ns,an,r=struct.unpack_from('<III',b,q);sz,res,typ,val=struct.unpack_from('<HBBI',b,q+12)
    attrs[strings[an][0]]=(q,typ,val,r)
   def rep_str(i,new):
    old,p,n,e=strings[i];newbytes=new.encode(e);assert len(newbytes)==n
    b[p:p+n]=newbytes
   if name=='manifest':
    q,t,v,r=attrs['versionCode'];assert t==0x10 and 7628004<v<7629004 and build>v-7628004
    struct.pack_into('<I',b,q+16,7628004+build); changed+=1
    q,t,v,r=attrs['versionName'];assert t==3 and strings[v][0].startswith('7.628.4-')
    rep_str(v,'7.628.4-'+str(build));changed+=1
   if name=='meta-data' and 'name' in attrs and attrs['name'][1]==3 and strings[attrs['name'][2]][0]=='uniqueappversionid':
    q,t,v,r=attrs['value']; assert t==3;uuid.UUID(strings[v][0])
    new=str(uuid.uuid5(uuid.NAMESPACE_URL,f'mech-project/{build}/gpu/{hashlib.sha256(S).hexdigest()}'))
    rep_str(v,new);changed+=1
  pos+=size
 assert pos==len(b) and changed==3,changed
 return b
def sig(n):
 return bool(re.match(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))$',n,re.I))
with zipfile.ZipFile(src) as z,zipfile.ZipFile(out,'w',allowZip64=True) as w:
 for info in z.infolist():
  n=info.filename
  if sig(n):continue
  data=z.read(n)
  if n=='AndroidManifest.xml':data=patch_axml(data)
  if n=='assets/bmmClientCC.swf':data=S
  # ZIP extra fields from earlier alignments must not be copied.
  info.extra=b''
  w.writestr(info,data,compress_type=info.compress_type,compresslevel=6)
with zipfile.ZipFile(src) as z,zipfile.ZipFile(out) as w:
 assert set(w.namelist())=={n for n in z.namelist() if not sig(n)}
 assert all(z.read(n)==w.read(n) for n in w.namelist() if n not in ['AndroidManifest.xml','assets/bmmClientCC.swf'])
 assert w.read('assets/bmmClientCC.swf')==S
 print('verified all unchanged original owner APK entries, exact new SWF, and 3 manifest changes')
