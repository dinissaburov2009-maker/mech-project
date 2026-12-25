"""Validate the game-only 2026-12-25 event delta; never activate event locations."""
import copy,json
from pathlib import Path
PATH=Path('data/original_campaign_gameplay_delta_2026-12-25.json')
CHANGED_IDS={'10100','10101','10106','10112','10115','10117','10119','10121','10278'}
NEW_ID='10297'
MISSION_FIELDS={'difficultyMultiplier','min','max','mechsPerPlayer','enemyPowerRating','clanBossTickets','firstClearRewardTokens','battleCreditsCost'}
REWARD_FIELDS={'tokens','boxes','xp','gold'}
BOSS_NAMES={'KING CLAW','PUMPKINATOR'}
def validated(initial):
    delta=json.loads(PATH.read_text(encoding='utf-8'))
    assert set(delta)=={'source','changed_story0_mission_values','added_boss_gameplay_records','event_dungeons'}
    old=initial['general']['campaignMissionsData']['0']
    changed=delta['changed_story0_mission_values']
    assert set(changed)==CHANGED_IDS|{NEW_ID}
    assert CHANGED_IDS<=old.keys() and NEW_ID not in old
    uncertain=set()
    for location,rows in changed.items():
        assert int(location)>=10000 and len(rows)==3
        for mode,row in enumerate(rows):
            assert set(row)==MISSION_FIELDS and row['mechsPerPlayer']==1 and row['difficultyMultiplier']>0
            assert row['enemyPowerRating']>=0 and row['battleCreditsCost']>0 and row['firstClearRewardTokens']>=0
            for field in ('min','max'):
                assert set(row[field])==REWARD_FIELDS and row[field]['gold']>=0 and row[field]['xp']>=0
            assert row['min']['xp']==row['max']['xp'] and row['min']['gold']<=row['max']['gold']
            if location in old:
                prior=old[location][mode]
                diff={k for k in row if row[k]!=prior[k]}
                assert diff<= {'max'}
                if diff: uncertain.add(('0',location,mode))
            else:
                assert row['min']==row['max'] and row['min']['boxes']==[]
    assert len(uncertain)==10
    bosses=delta['added_boss_gameplay_records']
    assert set(bosses)==BOSS_NAMES and not BOSS_NAMES & initial['missionBossData'].keys()
    assert set(delta['event_dungeons'])=={NEW_ID}
    event=delta['event_dungeons'][NEW_ID]
    assert event['campaignID']==int(NEW_ID) and event['id']==NEW_ID and event['bossID']==['XMAS ENFORCER']
    assert 'XMAS ENFORCER' in initial['missionBossData']
    return changed,bosses,uncertain

def conservative_native_initial(initial):
    """Only update evidence-backed tables; leave dungeon schedule/map records untouched."""
    changed,bosses,uncertain=validated(initial)
    initial=copy.deepcopy(initial)
    for location,rows in changed.items():
        rows=copy.deepcopy(rows)
        for mode,row in enumerate(rows):
            if ('0',location,mode) in uncertain: row['max']=copy.deepcopy(row['min'])
        initial['general']['campaignMissionsData']['0'][location]=rows
    initial['missionBossData'].update(copy.deepcopy(bosses))
    return initial
