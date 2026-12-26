"""Actual native button types: prevent undefined-property error #1010."""
from pathlib import Path
root=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
vs=(root/'screens/vs/BMScreenVS.as').read_text()
card=(root/'screens/vs/BMVSPickMechInterface.as').read_text()
basic=(root/'mobiles/buttons/BMBasicButton.as').read_text()
inter=(root/'mobiles/buttons/BMIntractable.as').read_text()
legacy=(root/'mobiles/buttons/BMButtonCore.as').read_text()
assert 'public var btnReady:BMBasicButton;' in vs and 'public var btnCancel:BMButton_pictureE;' in vs
assert 'public var btnSelect:BMBasicButton;' in card and 'public var btnDeselect:BMBasicButton;' in card
assert 'class BMBasicButton extends BMIntractable' in basic
assert 'public function isEnabled() : Boolean' in inter and 'return this._enabled;' in inter
assert 'buttonCore' not in basic and 'buttonCore' not in inter and 'mouseHitArea' not in basic and 'mouseHitArea' not in inter
assert 'public function isButtonEnabled() : Boolean' in legacy
assert 'private var _btnClaim:BMBasicButton;' in (root/'screens/battleResult/BMScreenBattleResultPremium.as').read_text()
assert 'public var continueBtn:BMBasicButton;' in (root/'screens/battleResult/BMScreenBattleResult.as').read_text()
s=Path('scripts/LocalArenaMatch.as').read_text()
ready=s[s.index('private static function pickReadyHit'):s.index('private static function deferCancelFromInput')]
assert 'b.isEnabled()' in ready and 'searchVS.btnReady.isEnabled()' in ready and 'buttonCore' not in ready
cards=s[s.index('private static function pickCardButton'):s.index('private static function dispatchPickCard')]
assert 'b.isEnabled()' in cards and 'buttonCore' not in cards and 'button.mouseHitArea' not in cards and 'var hit:DisplayObject=button as DisplayObject;' in cards
assert 'searchInputArea=ready?(vs.btnReady as DisplayObject):(vs.btnCancel.mouseHitArea as DisplayObject);' in s
assert 'exitKind=="reward"?exitButton.isEnabled():exitButton.buttonCore.isButtonEnabled()' in s
assert 'if(kind!="reward")try{exitArea=button.mouseHitArea as DisplayObject;}' in s
back=s[s.index('private static function searchBackHit'):s.index('private static function pickReadyHit')]
assert 'b.buttonCore.isButtonEnabled()' in back
# Model the original BMBasicButton API, deliberately no buttonCore. Native
# sequence: 3 preselected, deselect slot1, reselect to put slot1 last, Ready.
class Basic:
 def __init__(self):self.visible=True;self.enabled=True
 def isEnabled(self):return self.enabled
b=Basic();assert not hasattr(b,'buttonCore')
selected=[1,2,3];assert b.isEnabled();selected.remove(1);b.enabled=len(selected)==3;assert not b.isEnabled();selected.append(1);b.enabled=len(selected)==3
assert selected==[2,3,1] and b.isEnabled()
print('Native BMBasicButton Ready/card/reward type and real display bounds; legacy Back/Quit/rank API preserved; 3v3 reorder and enabled state model passed.')
