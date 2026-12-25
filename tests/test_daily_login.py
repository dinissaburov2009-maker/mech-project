import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()));import offline_catalog as c
with zipfile.ZipFile('reports/capture.zip') as z:
 table=json.loads(z.read('original_capture_clean.json'))['initial']['general']['dailyLoginStreakData']
assert set(table)==set(map(str,range(1,22)))
assert sum(x.get('gold') or 0 for x in table.values())==60000
assert sum(x.get('tokens') or 0 for x in table.values())==40
assert sum(x.get('battleCredits') or 0 for x in table.values())==80
assert {b for x in table.values() for b in (x.get('boxes') or [])}=={'1','2'}
assert table['14']['items'][0]['data']['itemID']==11691
rows,mapping,_=c.catalog()
assert mapping[11691]==11691 and any(r['itemID']==11691 and r['fullName']=='Power Unit' and r['displayLevel']==1 for r in rows)
s=Path('scripts/LocalDaily.as').read_text()
assert 's.lastDay>=day()' in s and 'slot==21?1:slot+1' in s
assert 'OfflineCatalog.boxPick' in s and 'dm.saveGuestData("local daily login")' in s
assert 'dm.guestSharedObject.data.mechDailyLogin=previous' in s
print('Original 21-slot login calendar, exact fixed item and transactional local claim verified.')

assert "setTimeout(checkHangar,1500,8)" in s and "SCR_MAIN_MENU" in s
assert "sm.readdScreenIntoTopLayer(sc().SCR_DAILY_LOGIN_STREAK_BONUS)" in s
assert 'LAB: daily' not in Path('scripts/AdminUI.as').read_text()
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 def code(cls,method):
  r=g.Reader(abc,bodies[classes[cls][method][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
 assert code('BMScreenDailyLoginStreakBonus','mouseHitAreaClickedSub')==b'\xd0\x30\x60'+g.enc(admin)+b'\x24\x1c\xd0\x4f'+g.enc(admin+2)+b'\x02\x47'
 desc=code('BMScreenDailyLoginStreakBonus','languageUpdate')
 assert bytes.fromhex('60852b66843766d4b701') not in desc
 assert g.pad(b'\x24\x15',10) in desc
 break
else:raise AssertionError('No game ABC')
print('Native claim dispatch, exact 21-day description, hangar presentation and no LAB controls verified.')
assert 'hit.addEventListener(MouseEvent.CLICK' in s and 'event.stopImmediatePropagation()' in s
assert 'isScreenOpened(sc().SCR_DAILY_LOGIN_STREAK_BONUS))claim(calendar)' in s

assert "box:int=1001" in s
