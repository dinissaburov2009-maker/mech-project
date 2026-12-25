import json,sys,zipfile
from pathlib import Path
with zipfile.ZipFile('reports/capture.zip') as z:t=json.loads(z.read('original_capture_clean.json'))['initial']['general']
assert t['createClanCost']==5000 and t['clanMaxMembers']==24
s=Path('scripts/LocalClanPanel.as').read_text()
assert 'COST:uint=5000' in s and 'MAX_MEMBERS:int=24' in s and 'p.gold-=COST' in s
assert 'delete root.mechLocalClan' in s and 'LocalArenaGhost.validate' in s and 'Already in local clan.' in s
assert 'No live members or server rewards' in s and 's.members.length>=MAX_MEMBERS-1' in s
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 r=g.Reader(abc,bodies[classes['BMScreenTransitionsManager']['communityClanClicked'][1]][0]);n=r.many(5)[-1];code=abc[r.p:r.p+n]
 assert code==b'\xd0\x30\x60'+g.enc(admin)+b'\x24\x1f\xd0\x4f'+g.enc(admin+2)+b'\x02\x47'
 r=g.Reader(abc,bodies[classes['BMScreenClanCreate']['createClicked'][1]][0]);n=r.many(5)[-1];code=abc[r.p:r.p+n]
 assert code==b'\xd0\x30\x60'+g.enc(admin)+b'\x24\x21\xd0\x4f'+g.enc(admin+2)+b'\x02\x47'
 assert 'sm.addScreen("screenClanCreate");sm.screenClanCreate.refreshScreen()' in s and 'screen.txtInputName.text' in s
 break
else:raise AssertionError('No native game ABC')
print('Original clan cost/capacity, local transaction and validated private ghost roster; no server transition.')

assert "PASTE NAME" in s and "SAVE NAME" in s and "Clipboard.generalClipboard.getData(ClipboardFormats.TEXT_FORMAT)" in s
rename=s[s.index("private static function saveName"):s.index("private static function close")];assert "s.name=name" in rename and "s.name=old" in rename and "p.gold" not in rename
