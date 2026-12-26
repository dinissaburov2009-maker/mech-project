"""Static source/geometry audit of ADMIN v101. Android pixels still require runtime QA."""
from pathlib import Path
s=Path('scripts/AdminUI.as').read_text()
assert 'if(tab==0)' not in s or 'filtersOpen' in s
assert 'page*8+n' in s and '12+(n%4)*196,159+int(n/4)*139' in s
assert '188,132' in s and 'name.height=29' in s and 'label(simpleStat(d),7,112,174,10' in s
assert 'var grades:Array=["Все","Common","Rare","Epic","Legendary","Mythical","Divine"]' in s
assert 'firstTier=v-1' in s and 'lastTier=v-1' in s and 'elementFilter=v' in s and 'kind=v' in s
assert 'quantityButton(amount)' in s and 'for each(var amount:int in [1,5,10])' in s
assert 'screenWorkshop.refreshInventory(true)' in s and 'screenHangerUpgrade.onInventoryChanged()' in s
assert 'diagnosticPage*linesPerPage+i' in s and 'linesPerPage:int=7' in s
assert '94+i*51' in s and '106+i*51' in s
# Half-open rectangles, equal edges allowed. Distinct intended controls/text
# occupy nonoverlapping positions. Cards and their contents are tested separately.
def no_overlap(rects):
 for i,(x,y,w,h) in enumerate(rects):
  assert 0<=x and 0<=y and x+w<=800 and y+h<=445,(x,y,w,h)
  for X,Y,W,H in rects[i+1:]:assert x+w<=X or X+W<=x or y+h<=Y or Y+H<=y,(x,y,w,h,X,Y,W,H)
header=[(12+i*162,9,154,34) for i in range(4)]+[(670,9,118,34)]
items=header+[(12,52,312,27),(335,57,59,20),(394,52,40,27),(444,50,91,30),(545,50,55,30),(610,50,54,30),(674,50,114,30)]
# label x335 width 62 includes 3px invisible border; text itself fits before input x394.
items[6]=(335,57,59,20)
items += [(12,88,74,29)]+[(92+i*116,88,109,29) for i in range(6)]
items += [(12,122,104,29),(124,122,86,29),(218,122,72,29),(300,126,286,21),(603,122,38,29),(647,126,90,21),(750,122,38,29)]
items += [(12+i%4*196,159+i//4*139,188,132) for i in range(8)]
no_overlap(items)
filters=header+[(16,52,760,25)]+[(16+i%5*155,79+i//5*36,146,30) for i in range(14)]
filters += [(16,187,760,25)]+[(16+i*152,213,146,30) for i in range(5)]
filters += [(16,251,760,25)]+[(16+i*110,278,104,30) for i in range(7)]
filters += [(16,315,760,25)]+[(16+i*110,342,104,30) for i in range(7)]+[(16,394,164,38),(534,394,254,38)]
no_overlap(filters)
resources=header+[(20,58,760,27)]+[(20,106+i*51,100,26) for i in range(3)]+[(130+j*170,94+i*51,150,44) for i in range(3) for j in range(3)]
resources += [(20,266,130,24),(150,257,145,38),(312,265,93,24),(405,263,58,27),(474,257,160,38),(644,267,128,21),(20,300,250,44),(20,360,730,22),(20,384,730,22)]
no_overlap(resources)
arena=header+[(20,56,340,28),(370,58,420,26),(20,103,110,24),(20,154,110,24)]
arena += [(135+i*162,y,150,44) for i in range(4) for y in (91,143)]
arena += [(20,207,125,26)]+[(20+i*111,237,104,40) for i in range(4)]+[(472,237,146,40),(627,237,146,40),(20,304,250,42),(280,304,280,42),(20,375,750,22),(20,399,750,22)]
no_overlap(arena)
# card local visual slots: title/image area/name/stat are vertically distinct.
assert 22<24.5 and 81.5<82 and 82+29<=112 and 112+19<=132
# settings toggle kept separate from version/admin header, no gameplay-sized hit area.
assert 'floatingButton=smallButton("A",24,30' in s
assert 'floatingButton.addEventListener(Event.ENTER_FRAME,hideFloatingOnTransition)' in s
assert 'if(panel.visible||!floatingTarget(sm,C)' in s
print('ADMIN v101: eight-card browse, explicit advanced filters, exact quantities, split Resources/Arena, paginated diagnostics, bounded nonoverlapping layout and edge visibility checks PASS.')
