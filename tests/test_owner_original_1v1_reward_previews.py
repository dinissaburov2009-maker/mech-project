"""Owner's 228 original 1v1 reward previews vs both captured tables.

This tests displayed base reward metadata, not map-object gold, actual
settlement, hidden drop probabilities, or locked fuel. Tokens absent after
completion remain missing observations, not zero first-clear tokens.
"""
import csv
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / 'data/owner_original_1v1_reward_previews.csv').open(newline='') as f:
    rows = list(csv.DictReader(f))
with zipfile.ZipFile(ROOT / 'reports/capture.zip') as archive:
    captured = json.loads(archive.read('original_capture_clean.json').decode('utf-8-sig'))[
        'initial']['general']['campaignMissionsData']['0']
reference = json.loads((ROOT / 'original_server_data.json').read_text(encoding='utf-8-sig'))[
    'campaignMissionsData']['0']
manager = (ROOT / 'extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
calls = re.findall(r'this\.(createWorldMap\w+LocationData)\((.*?)\);', manager)
slots = {str(i) for i, (name, _) in enumerate(calls) if name == 'createWorldMapMissionLocationData'}
expected_keys = {(slot, mode) for slot in slots for mode in ('0','1','2')}
assert len(slots) == 76 and len(rows) == len(expected_keys) == 228
assert {(r['slot'], r['mode']) for r in rows} == expected_keys
assert len({(r['chapter'], r['path'], r['mission'], r['mode']) for r in rows}) == 228
count = Counter()
for r in rows:
    slot, mode = r['slot'], int(r['mode'])
    bail = (r['chapter'], r['path'], r['mission'], mode)
    gold, xp = int(r['observed_gold']), int(r['observed_xp'])
    rule = (5,10,15)[mode] if r['boss']=='1' else (2,3,4)[mode] if r['path']=='side' else (1,2,3)[mode]
    for data in (captured, reference):
        v = data[slot][mode]
        assert v['min']['gold'] == v['max']['gold'] == gold, bail
        assert v['min']['xp'] == v['max']['xp'] == xp, bail
        assert v['firstClearRewardTokens'] == rule, bail
        assert v['min']['boxes'] == [], bail
        assert v['max']['boxes'] in ([], [25]), bail
        expected_box = '0-1' if v['max']['boxes'] else ''
        assert r['observed_mix_box_range'] == expected_box, bail
        if r['observed_tokens'] != '':
            assert int(r['observed_tokens']) == v['firstClearRewardTokens'], bail
        if r['observed_fuel'] != '':
            assert int(r['observed_fuel']) == v['battleCreditsCost'], bail
    assert (r['button'] == 'Locked') == (r['observed_fuel'] == ''), bail
    count['gold_xp'] += 1
    count['tokens_visible'] += r['observed_tokens'] != ''
    count['fuel_visible'] += r['observed_fuel'] != ''
    count['mix_possible'] += r['observed_mix_box_range'] == '0-1'
assert count == {'gold_xp':228,'tokens_visible':101,'fuel_visible':153,'mix_possible':219}, count
assert {(r['slot'],r['mode']) for r in rows if not r['observed_mix_box_range']} == {
    (slot, mode) for slot in ('0','1','9') for mode in ('0','1','2')}
print('PASS: 228/228 G/XP and box-range, 101/101 visible tokens, 153/153 visible fuel; 127 token and 75 fuel observations absent.')
