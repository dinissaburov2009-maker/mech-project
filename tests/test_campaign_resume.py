import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
source=Path('scripts/LocalCampaignResume.as').read_text()
assert 'int(p.missionID)-1' in source and 'p.getMapProgress(story,mode)[slot]' in source and 'p.getDungeonProgress' in source
assert 'found.length==1' in source and 'matched&&!found.length&&terminal' in source
assert 's=="x"||s=="v"' in source and 'saved.terminal&&discard(dm,saved,false)' in source
assert 'displayCustomYesNoQuestion' in source and 'if(!yes||p.missionID!=id||p.mission_layout!=layout)return;' in source
assert 'if(!explicit&&(!saved||!saved.terminal))return false;' in source
assert 'p.clearMissionData();' in source and 'p.updateMissionProgress(saved.story,saved.slot,previous=="r"?"v":"x",saved.mode)' in source
assert 'setTimeout(function():void' in source and source.index('sm.removeScreen("screenConfirmation");',source.index('setTimeout(')) < source.index('map.missionAborted(0,0,null)')
assert 'mechCampaignAbort' in source and 'root.profile.missionID!=0' in source
assert 'return LocalCampaignResume.blocked(dm);' in Path('scripts/LocalArenaMatch.as').read_text()
assert 'if(!explicit&&(!saved||!saved.terminal))return false;' in source and 'if(!saved){' in source
assert 'p.setCurrentMissionSlot(saved.slot);p.setCurrentMissionMode(saved.mode)' in source
assert 'sm.screenMissionBaseMap.refreshScreen(false)' in source and 'sm.addScreen("screenMissionBaseMap")' in source
assert 'createMissionLocally(' not in source and 'battleCredits' not in source
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 assert [names[admin+i][2] for i in [13,14]]==['resumeLocalCampaign','recordLocalCampaign']
 def code(c,m):
  r=g.Reader(abc,bodies[classes[c][m][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
 assert code('BMScreenMainMenu','onCampaignButtonHitSub').startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\x46'+g.enc(admin+13)+b'\x01\x12\x01\x00\x00\x47')
 assert b'\x60'+g.enc(admin)+b'\x60'+g.enc(5509)+b'\x4f'+g.enc(admin+14)+b'\x01' in code('BMScreenMissionWorldMap','enterMission')
 abort=code('BMScreenMissionBaseMap','abortingMission')
 assert abort.endswith(b'\x60'+g.enc(admin)+bytes([0x24,84,0xd0])+b'\x4f'+g.enc(admin+2)+b'\x02\x47')
 break
else:raise AssertionError('No native game ABC')
print('Native campaign button resumes the saved map and records its original slot/mode before saving; no second fuel debit or map creation.')

ghost=Path("scripts/LocalArenaGhostPanel.as").read_text();assert "PASTE CODE" in ghost and "Clipboard.generalClipboard.getData(ClipboardFormats.TEXT_FORMAT)" in ghost and "length>8192" in ghost

# Hydration can clear native missionID/layout before persisting the old SOL.
# The additional guard must prove the same terminal mission in saved metadata,
# reject any active variant, and keep wallet/package/progress/inventory intact.
reconcile=source[source.index('private static function discardStoredTerminal'):source.index('public static function blocked')]
for expected in ['row.id!=raw.missionID','raw.currentStoryID!=row.story','raw.currentMissionSlot!=row.slot','raw.currentMissionMode!=row.mode','!terminal(rawFlag','if(active(rawFlag','int(p.missionID)!=0','for(var key:String in raw)out[key]=raw[key]','root.profile=out','root.profile=raw','meta[k].story!=row.story']:
    assert expected in reconcile,expected
assert 'dm.saveGuestData(' not in reconcile and 'root.items=' not in reconcile
# A missing resume row may use the stronger exact abort marker, but a
# present malformed row or missing/mismatched marker must still fail closed.
assert 'if(!root.hasOwnProperty("mechCampaignResume"))' in reconcile
assert 'if(!marker||marker.layout!==raw.mission_layout)return false;' in reconcile
assert 'row=marker;' in reconcile and reconcile.index('row=marker;')<reconcile.index('if(!row||row.version!=1')
assert 'if(had["mechCampaignAbort"]&&(meta["mechCampaignAbort"].slot!=row.slot||meta["mechCampaignAbort"].layout!=raw.mission_layout))return false' in reconcile
assert 'if(raw&&raw.missionID>0&&raw.mission_layout)return !discardStoredTerminal(dm,raw);' in source
opening=source[source.index('public static function open('):]
assert 'if(discardStoredTerminal(dm,raw))return false;' in opening and 'No saved data was erased.' in opening
print("Stored terminal tail requires matching story/slot/mode and no active difficulty, paid queue and profile preserved.")
