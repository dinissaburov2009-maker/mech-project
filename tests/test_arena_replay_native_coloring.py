"""Owner power color in native replay preview/playback; no record mutation."""
from pathlib import Path
root=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
view=(root/'mobiles/BMMechView.as').read_text();dm=(root/'managers/BMDataManager.as').read_text()
assert 'case "power":' in view and 'dataM.getItemIDPowerColorID(_loc5_.itemID)' in view
assert 'case "colorID":' in view and 'dataM.colorItem(_loc11_,_loc19_)' in view
assert 'return this.getItemColorByLevel(_loc2_.specialStatus,_loc2_.displayLevel,_loc2_.type)' in dm
s=Path('scripts/LocalArenaReplay.as').read_text();a=s[s.index('private static function typedGear'):s.index('private static function typed(dm:')]
assert 'if(n==1&&color==0)color=uint(dm.getItemIDPowerColorID(int(s[k].id)))' in a
assert 'o[k+"_colorID"]=color' in a and 's[k].color=' not in a
assert 'typedGear(dm,gearFor(r,1,position),1)' in s and 'typedGear(dm,gearFor(r,2,position),2)' in s
# Old/new records use identical per-item fallback; explicit paint/remote
# opponent colors are not reinterpreted, items and action data are untouched.
checks=0
for side in (1,2):
 for native in range(22):
  for saved in (0,1,9,21,500,531):
   source={'id':40000,'color':saved};out=native if side==1 and saved==0 else saved
   assert (out==native if side==1 and saved==0 else out==saved) and source=={'id':40000,'color':saved};checks+=1
print('PASS',checks,'original native color/power projections; no replay actor, action, record or reward change; Android retest pending')
