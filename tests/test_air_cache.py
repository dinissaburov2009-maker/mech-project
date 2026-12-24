"""Ensure AIR's activity cache key is updated without modifying app identity."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path("scripts").resolve()))
from air_cache import cache_id,replace_id

old="c8f6509a-a570-447f-8ac7-66457cd37b73"
manifest='''<manifest package="air.com.supermechs.offline">
<application><activity android:name="air.com.supermechs.superapp.AIRAppEntry">
<meta-data android:name="uniqueappversionid" android:value="'''+old+'''"/>
<meta-data android:name="initialcontent" android:value="bmmClientCC.swf"/>
</activity></application></manifest>'''
a=cache_id(44,b"swf")
assert a==cache_id(44,b"swf") and a!=old
assert len({a,cache_id(43,b"swf"),cache_id(44,b"new swf"),cache_id(44,b"swf","direct")})==4
assert replace_id(manifest,a)==manifest.replace(old,a)
for invalid in [manifest.replace("uniqueappversionid","other"),manifest+manifest]:
    try:replace_id(invalid,a)
    except ValueError:pass
    else:raise AssertionError("Invalid manifest was accepted")
print("AIR cache UUID tests passed: build/SWF/variant changes; no other manifest fields changed.")
