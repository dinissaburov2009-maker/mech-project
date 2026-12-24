"""Audit original APK art/runtime against an offline APK (read-only).
Usage: python3 tests/test_apk_art.py original.apk offline.apk
"""
import hashlib
import struct
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET

ASSETS = ['itemsLibrary1.swf','itemsLibrary2.swf','itemsLibrary3.swf',
          'generalLibrary.swf','generalLibraryExt.swf']

def digest(data):
    return hashlib.sha256(data).hexdigest()

def swf_tags(data):
    assert data[:3] in (b'CWS',b'FWS')
    b=zlib.decompress(data[8:]) if data[:3]==b'CWS' else data[8:]
    off=(5+4*(b[0]>>3)+7)//8+4
    header=b[:off]
    result=[]
    while off+2<=len(b):
        t,=struct.unpack_from('<H',b,off);off+=2
        n,t=t&63,t>>6
        if n==63:
            n,=struct.unpack_from('<I',b,off);off+=4
        d=b[off:off+n];off+=n
        assert len(d)==n
        if t not in (72,82):
            result.append((t,digest(d)))
    assert off==len(b)
    return header,result

def descriptor(z):
    root=ET.fromstring(z.read('assets/META-INF/AIR/application.xml'))
    ns={'air':root.tag.split('}')[0][1:]}
    def value(name):
        e=root.find('.//air:'+name,ns)
        return e.text if e is not None else None
    return {k:value(k) for k in ('renderMode','requestedDisplayResolution','content','aspectRatio')}

def audit(original,offline):
    with zipfile.ZipFile(original) as a, zipfile.ZipFile(offline) as b:
        for lib in ASSETS:
            p='assets/'+lib
            d1,d2=digest(a.read(p)),digest(b.read(p))
            assert d1==d2,('graphic library changed',p)
            print(p,d1)
        p='assets/bmmClientCC.swf'
        h1,t1=swf_tags(a.read(p));h2,t2=swf_tags(b.read(p))
        assert h1==h2 and t1==t2,'original SWF frame or non-code graphic tags changed'
        print('Original non-ABC tags:',len(t1))
        libs=[n for n in a.namelist() if n.startswith('lib/') and n.endswith('.so')]
        for p in libs:
            assert digest(a.read(p))==digest(b.read(p)),('native library changed',p)
        print('Original native libraries:',len(libs))
        print('Original window:',descriptor(a),'Offline window:',descriptor(b))

if __name__=='__main__':
    assert len(sys.argv)==3, __doc__
    audit(sys.argv[1],sys.argv[2])
