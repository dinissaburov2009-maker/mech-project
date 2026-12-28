"""Original native loader order and narrow candidate dispatch, static/compiled evidence."""
from pathlib import Path
import runpy,sys
daily=runpy.run_path('tests/test_daily_quests_native.py')
g=daily['g']; parser=daily['parse_with_static']
from hashlib import sha256
p=Path('scripts/fix_admin.py').read_text()
assert p.count('if (op==9) {')==1
start=p.index('if (op==9) {'); end=p.index('if (op==10) {',start)
section=p[start:end]
assert section.count('setTimeout(function():void')==1
assert 'questData.myProfile===questProfile && questData.questsManager===questManager' in section
assert 'quests(null);' in section and '},1);' in section
assert 'if (op==10) { quests(null,p); return; }' in p
assert 'q.parsePlayerQuestData(progress,daily,achievements,null);' in p
assert 'q.onQuestDataUpdated();' in p
# Inspect original native control-flow and preserved source contracts.
native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
sm=(native/'managers/BMScreensManager.as').read_text()
a=sm[sm.index('public function addScreen('):sm.index('public function readdScreenIntoTopLayer(')]
assert a.index('this[param1].initialize();')<a.index('this.addScreenIntoLayer(param1);')<a.index('this.openedScrenes[param1] = param1;')
screen=(native/'screens/quests/BMScreenQuests.as').read_text()
assert 'dataM.questsManager.loadQuestData();' in screen
assert 'this.selectTab(this._selectedTab);' in screen
manager=(native/'managers/quests/BMQuestsManager.as').read_text()
assert 'if(screensM.isScreenOpened(BMScreensManager.SCR_QUESTS))' in manager
assert 'screensM.screenQuests.onQuestsDataUpdated();' in manager
def compiled(path, cls, name):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=parser(abc)
        if cls in classes and name in classes[cls]:
            start,_,_=bodies[classes[cls][name][1]]
            r=g.Reader(abc,start);r.many(4);size=r.u()
            return names,abc[r.p:r.p+size]
    raise AssertionError((cls,name))
names,body=compiled(sys.argv[1],'MechAdmin','localBase')
ids=[i for i,v in names.items() if v[2]=='setTimeout']; assert ids
assert any(bytes([op])+g.enc(i)+b'\x02' in body for i in ids for op in [0x46,0x4f])
for cls,method in [('BMScreenQuests','loadQuestsData'),('BMScreenQuests','onQuestsDataUpdated'),('BMScreenQuests','selectTab'),('BMQuestsManager','onQuestDataUpdated')]:
    assert compiled('raw_assets/bmmClientCC.swf',cls,method)[1]==compiled(sys.argv[1],cls,method)[1],(cls,method)
print('Original native ordering, real list callback, native loading/list/selection untouched, compiled async op9; synchronous op10 unchanged. Android runtime pending.')
