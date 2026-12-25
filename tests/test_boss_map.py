from pathlib import Path
import re
s=Path('scripts/LocalBossMap.as').read_text();hook=Path('scripts/fix_admin_ui.py').read_text()
assert 'p.currentStoryID!=0&&p.currentStoryID!=1&&p.currentStoryID!=3' in s and 'loc.bossID' in s and 'OfflineBosses.boss(' in s and 'dm.missionMapObjectDB["BS"]' in s
assert 'p.mission_layout=result' in s and 'LocalBossMap.prepare(dm); LocalCampaignResume.record(dm)' in hook
assert 'if(/^(BS|B1|B2|B3)$/.test(kind))return layout;' in s
assert 'groups.splice(best+1,0,"BS_"+tile)' in s and 'groups[best]="BS_"+tile' in s
assert 'prepare(dm)' not in Path('scripts/LocalCampaignResume.as').read_text()
# Validate the intended transformation on examples from the native templates.
def mark(layout):
 groups=[x.split('_') for x in layout.split('|')];best=None;rank=-1
 for i,g in enumerate(groups):
  if g[0] in ('BS','B1','B2','B3'):return layout
  r=2 if g[0] in ('ME','M1','M2','M3') else 1 if g[0] in ('TK','T1','T2','T3','JP','J1','J2','J3') else -1
  if len(g)>1 and r>=0 and r>=rank:best=i;rank=r
 if best is None:return layout
 tile=groups[best].pop()
 if len(groups[best])==1:groups[best]=['BS',tile]
 else:groups.insert(best+1,['BS',tile])
 return '|'.join('_'.join(g) for g in groups)
assert mark('L2_2|SE1_6_7_14_15|CA1_10_11|ME_3|XX_21_24|TK_18_19')=='L2_2|SE1_6_7_14_15|CA1_10_11|BS_3|XX_21_24|TK_18_19'
assert mark('ME_10_11|L1_6_7')=='ME_10|BS_11|L1_6_7'
assert mark('TK_2_3_6_7_10_11|SI1_9_12')=='TK_2_3_6_7_10|BS_11|SI1_9_12'
assert mark('BS_3|ME_5')=='BS_3|ME_5'
# The complete native story catalog and the sanitized capture must agree.
import json, zipfile
manager = Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text(encoding='utf-8')
story_lists = re.findall(r'_loc2_\.push\((\[[^\n]+?\])\);', manager)
boss_names = [name for row in story_lists[:3] for name in json.loads(row)]
assert len(boss_names) == 21 and len(set(boss_names)) == 21
with zipfile.ZipFile('reports/capture.zip') as archive:
    captured = json.loads(archive.read('original_capture_clean.json'))['initial']['missionBossData']
assert set(boss_names) <= set(captured)
# Preserve every position in all regular layouts; only change one hostile tile.
def cells(layout):
    result = {}
    for group in layout.split('|'):
        kind, *coords = group.split('_')
        for coord in coords:
            assert coord not in result
            result[coord] = kind
    return result
layouts = re.findall(r'_missionLayouts_regular\[\d+\]\.push\(\{.*?"layout":"([^"]+)"', manager, re.S)
assert len(layouts) == 29
for layout in layouts:
    before, after = cells(layout), cells(mark(layout))
    assert before.keys() == after.keys()
    changes = [k for k in before if before[k] != after[k]]
    assert len(changes) == 1 and after[changes[0]] == 'BS'
    assert before[changes[0]] in ('ME','M1','M2','M3','TK','T1','T2','T3','JP','J1','J2','J3')
    assert mark(mark(layout)) == mark(layout)
team = Path('scripts/LocalCampaignTeam.as').read_text(encoding='utf-8')
assert team.count('LocalBossMap.prepare(dm);') == 1
assert team.index('p.updateMissionData(mission)') < team.index('LocalBossMap.prepare(dm);') < team.index('LocalCampaignResume.record(dm);') < team.index('dm.saveGuestData("local campaign team create")')
assert 'p.currentStoryID==0&&p.currentMissionSlot==0' in s
print('Local boss map: all 21 named bosses covered; regular layouts preserve all coordinates, fresh team maps mark exactly one tile before persistence.')

assert "refreshMultiplayerCallToActionTutorialArrow" in hook and "Leave ordinary tutorial arrows intact" in hook
