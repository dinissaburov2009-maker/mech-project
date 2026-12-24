"""Invalidate ONLY AIR's extracted APK assets when a build changes."""
import hashlib
import re
import sys
import uuid
from pathlib import Path

PATTERN=re.compile(r'(<meta-data\b[^>]*?\bandroid:name="uniqueappversionid"\s+android:value=")([^"]+)(")')

def cache_id(build:int,swf:bytes,variant:str="gpu")->str:
    if build<1:
        raise ValueError("Invalid build number")
    # Same APK contents/build => same UUID; changed SWF/build => fresh cache.
    digest=hashlib.sha256(swf).hexdigest()
    return str(uuid.uuid5(uuid.NAMESPACE_URL,f"mech-project/{build}/{variant}/{digest}"))

def replace_id(manifest:str,ident:str)->str:
    uuid.UUID(ident)
    matches=list(PATTERN.finditer(manifest))
    if len(matches)!=1:
        raise ValueError("AIR activity uniqueappversionid missing or duplicated")
    uuid.UUID(matches[0].group(2))
    return PATTERN.sub(lambda m:m.group(1)+ident+m.group(3),manifest,count=1)

if __name__=="__main__":
    path=Path(sys.argv[1])
    build=int(sys.argv[3])
    variant=sys.argv[4] if len(sys.argv)>4 else "gpu"
    ident=cache_id(build,Path(sys.argv[2]).read_bytes(),variant)
    path.write_text(replace_id(path.read_text(encoding="utf-8"),ident),encoding="utf-8")
    print("AIR asset cache uniqueappversionid:",ident)
