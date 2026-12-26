"""ADMIN primary settings entry, optional explicit edge shortcut, original settings layout retained."""
from pathlib import Path
import sys,struct
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
ui=Path('scripts/AdminUI.as').read_text();errors=Path('scripts/AdminErrors.as').read_text();wrapper=Path('scripts/fix_admin_ui.py').read_text()
assert '★ ADMIN' not in ui and 'st.addChild(button)' not in ui and 'st.addChild(settingsVersion)' not in ui
assert 'sm.isScreenOpened(C.SCR_PROFILE_OPTIONS)' in ui and 'sm.screenProfileOptions.stage==null' in ui
assert 'sm.getTargetScreens().indexOf(C.SCR_PROFILE_OPTIONS)<0' in ui
assert 'if(button.parent!==screen)screen.addChild(button);' in ui
assert 'if(settingsVersion.parent!==screen)screen.addChild(settingsVersion);' in ui
assert 'if(button&&button.parent)button.parent.removeChild(button);' in ui
assert 'if(settingsVersion&&settingsVersion.parent)settingsVersion.parent.removeChild(settingsVersion);' in ui
assert 'button=smallButton("ADMIN",118,36' in ui and 'button.x=650;button.y=18' in ui
assert 'settingsVersion=label("Version "+ADMIN_BUILD,574,16,72,9' in ui
assert 'settingsToggle.x=574;settingsToggle.y=34' in ui
assert 'button.addEventListener(MouseEvent.MOUSE_DOWN,stopNativeSettingsTap)' in ui and 'button.addEventListener(MouseEvent.MOUSE_UP,stopNativeSettingsTap)' in ui
assert 'syncSettingsStage(screen.stage)' in ui and 'syncSettingsStage(null)' in ui
assert 'settingsStage.addEventListener(MouseEvent.MOUSE_DOWN,settingsStageDown,true,1000)' in ui
assert 'settingsStage.addEventListener(MouseEvent.MOUSE_UP,settingsStageUp,true,1000)' in ui
assert 'settingsStage.removeEventListener(MouseEvent.MOUSE_DOWN,settingsStageDown,true)' in ui and 'settingsStage.removeEventListener(MouseEvent.MOUSE_UP,settingsStageUp,true)' in ui
assert 'button.getBounds(settingsStage as DisplayObject).contains(e.stageX,e.stageY)' in ui
assert 'if(!screen||button.parent!==screen)return false;' in ui and 'if(hit&&pressed)' in ui
assert 'attemptSettingsAdmin("stage-up")' in ui and 'attemptSettingsAdmin("button-click")' in ui
assert 'ADMIN settings header attempted' in ui and 'ADMIN: ошибка' in ui
assert 'if(!screen||!button||button.parent!==screen)return;' in ui and 'closePanel();' in ui
assert 'localOutsideBattle();panelOrigin=origin;panel.visible=true' in ui
assert 'floatingEnabled:Boolean=false' in ui and 'SharedObject.getLocal("mechOfflineAdminUI1")' in ui
assert 'preferenceDisk.data.edgeShortcut===true' in ui and 'preferenceDisk.flush()!="flushed"' in ui
assert 'floatingButton.alpha=.58' in ui and 'floatingButton=smallButton("A",24,30' in ui
assert 'sm.isBattleOpened()||sm.isScreenOpened(C.SCR_BATTLE)||LocalArenaMatch.active||LocalArenaReplay.isPlaying()' in ui
assert 'C.SCR_MAIN_MENU,C.SCR_WORKSHOP,C.SCR_HANGER_UPGRADE' in ui
assert 'target!=name&&target!=C.SCR_TOP_BAR' in ui and 'hideFloatingOnTransition' in ui
assert 'st.addChild(floatingButton)' in ui and 'floatingButton.parent.removeChild(floatingButton)' in ui
assert 'pendingGhostUntil=new Date().time+12000' in ui and 'sm.screenTransitionsManager.multiplayerLadderClicked()' in ui
assert 'diagnosticInfo=info' in errors and 'if (made>0) pd.updateMechsWeight();' in errors
assert 'st.addChild(toast)' in errors and 'watchedEvents.addEventListener("uncaughtError",onCrash)' in errors
assert 'diag=label' not in errors and 'ADMIN_BUILD:String="v__BUILD__"' in errors and errors.count('__BUILD__')==1
assert 'errors.replace(\'__BUILD__\', build)' in wrapper
# Decode original native SWF placement for the title and first setting label.
class Bits:
    def __init__(self,d,p):self.d=d;self.i=p*8
    def n(self,num,signed=False):
        v=0
        for _ in range(num):v=(v<<1)|(self.d[self.i//8]>>(7-self.i%8)&1);self.i+=1
        return v-(1<<num) if signed and num and v>>(num-1) else v
    def rect(self):
        n=self.n(5);return [self.n(n,True)/20 for _ in range(4)]
    def matrix(self):
        if self.n(1):z=self.n(5);self.n(z,True);self.n(z,True)
        if self.n(1):z=self.n(5);self.n(z,True);self.n(z,True)
        z=self.n(5);x=self.n(z,True)/20;y=self.n(z,True)/20
        return x,y,(self.i+7)//8
T=g.read_swf('raw_assets/bmmClientCC.swf')[2]
sprite=next(d for t,w,d in T if t==39 and struct.unpack_from('<H',d)[0]==1809)
rects={struct.unpack_from('<H',d)[0]:Bits(d,2).rect() for t,w,d in T if t==37}
placements={};p=4
while p<len(sprite):
    h=struct.unpack_from('<H',sprite,p)[0];p+=2;n=h&63;t=h>>6
    if n==63:n=struct.unpack_from('<I',sprite,p)[0];p+=4
    d=sprite[p:p+n];p+=n
    if t not in (26,70):continue
    f=d[0];o=4 if t==70 else 3
    char=struct.unpack_from('<H',d,o)[0] if f&2 else None;o+=2 if f&2 else 0
    if not f&4:continue
    x,y,o=Bits(d,o).matrix()
    if f&32:placements[d[o:d.index(0,o)].decode()]=(char,x,y)
char,x,y=placements['txtTitle'];title_right=x+rects[char][1];assert title_right<574
char,x,y=placements['txtMusic'];first_setting_y=y+rects[char][2];assert first_setting_y>54
assert placements['mcSizer_btnBack'][1]<100
print(f'Original ProfileOptions title ends x={title_right}; first setting starts y={first_setting_y}; ADMIN+build+toggle fit exclusively top-right. Opt-in shortcut, diagnostics and error guard PASS.')
