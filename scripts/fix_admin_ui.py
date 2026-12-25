"""fix_admin.py с новым меню (scripts/AdminUI.as), затем мастерская возвращается к оригиналу."""
import struct
import zlib
from pathlib import Path


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Не найдено место для замены: ' + old)
    return text.replace(old, new)


src = Path('scripts/fix_admin.py').read_text(encoding='utf-8')
# APK economy: exact initial-tier IDs, not the pre-v38 legacy pool.
shop_start = src.index('            var pool:Array=[];\n            for each(var it:Object in data.itemsDB)')
shop_end = src.index('            if (!pool.length)', shop_start)
src = src[:shop_start] + '            var pool:Array=OfflineCatalog.boxPool(free);\n' + src[shop_end:]
# Choose rarity first using documented local estimate, then uniform ID.
src = once(src, 'var itemID:int=pool[int(Math.random()*pool.length)];',
    'var itemID:int=OfflineCatalog.boxPick(free,id==5,Math.random(),Math.random());')
# Rewrite only the APK factory implementation. The web build keeps its
# original --base-only implementation until its own catalog is migrated.
src = once(src, 'local.replace("__BASE_RULES__"', 'apk_factory(local).replace("__BASE_RULES__"')

def apk_factory(local):
    first = local.index('        var pool:Array = [];', local.index('private static function craft('))
    last = local.index('        check(pool.length>0,', first)
    local = local[:first] + '        var pool:Array = OfflineCatalog.factoryPool(recipe);\n' + local[last:]
    return once(local, 'var pick:Object = pool[int(Math.random()*pool.length)];\n            result.push(pick.itemID);',
                'var pick:int = pool[int(Math.random()*pool.length)];\n            check(dm.itemsDB[pick]!=null, "missing original factory item");\n            result.push(pick);')

src = once(src, '    private static const QUESTS:String', """    public static function campaignBoss(story:int,location:int,name:String,mode:int):Object {
        return OfflineBosses.boss(story,location,name,mode);
    }
    public static function bossColor(name:String):int { return OfflineBosses.color(name); }
    public static function tryCampaignOpponent(dm:Object,id:Number,mech:int):Boolean {
        return LocalArenaMatch.wantsOpponent(dm,id,mech) ? LocalArenaMatch.prepareOpponent(dm,id,mech) : OfflineOpponents.prepare(dm,id,mech);
    }
    public static function wrapLocalVS(screen:Object,callback:Function):Function { return LocalVS.wrap(screen,callback); }
    public static function finishArenaLocal(screen:Object,result:String):Boolean { return LocalArenaMatch.finishLocally(screen,result); }
    public static function returnArenaLobby(dm:Object):Boolean { return LocalArenaMatch.returnLobby(dm); }
    public static function continueArenaResult(screen:Object):Boolean { return LocalArenaMatch.continueResult(screen); }
    public static function upgradeLocalArenaSkill(id:uint,callback:Function):void { LocalArenaEconomy.upgrade(id,callback); }
    public static function resumeLocalCampaign(screen:Object):Boolean { return LocalCampaignResume.open(screen); }
    public static function recordLocalCampaign(dm:Object):void { LocalBossMap.prepare(dm); LocalCampaignResume.record(dm); }
    private static const QUESTS:String""")

src = once(src, '    public static function consumeQuestReward(owner:Object,row:Object):Boolean {',
    '    public static function consumeQuestReward(owner:Object,row:Object):Boolean {\n        if(LocalDaily.consume(owner,row))return true;')

ui = Path('scripts/AdminUI.as').read_text(encoding='utf-8')
# put() принимает не только кнопки, но и текст.
ui = ui.replace('put(c:Sprite,', 'put(c:DisplayObject,')
# ADMIN lists maximum-level variants; shop/factory use the initial tier.
ui = once(ui, '"charge","hook"];', '"charge","harpoon"];')
ui = once(ui, '"Прочие"', '"Божест."')
ui = once(ui, 'if (!d || d.itemID<=0 ||', 'if (!d || !OfflineCatalog.has(d.itemID) ||')
ui = once(ui, 'c.addChild(name);', """c.addChild(name);
        var stat:String=d.weight+" кг";
        if (d.damageBase>0) stat+="  "+d.damageBase+"–"+(d.damageBase+d.damageAddon);
        else if (d.HPBase>0) stat+="  "+d.HPBase+" HP";
        c.addChild(label(stat,4,0,117,11,0xF5D17A));""")
ui = once(ui, ' • нажми на карточку, чтобы получить', ' • ItemCache • нажми для выдачи')
src = once(src, '    local = Path("scripts/LocalBase.as")', """    from offline_catalog import generate
    Path(work + "/admin/OfflineCatalog.as").write_text(generate(), encoding="utf-8")
    from offline_bosses import generate as generate_bosses
    Path(work + "/admin/OfflineBosses.as").write_text(generate_bosses(), encoding="utf-8")
    Path(work + "/admin/OfflineOpponents.as").write_text(Path("scripts/OfflineOpponents.as").read_text(encoding="utf-8"), encoding="utf-8")
    Path(work + "/admin/LocalArena.as").write_text(Path("scripts/LocalArena.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaGhost.as").write_text(Path("scripts/LocalArenaGhost.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaMatch.as").write_text(Path("scripts/LocalArenaMatch.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaGhostPanel.as").write_text(Path("scripts/LocalArenaGhostPanel.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaLeague.as").write_text(Path("scripts/LocalArenaLeague.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalBattleRecovery.as").write_text(Path("scripts/LocalBattleRecovery.as").read_text(encoding="utf-8"),encoding="utf-8")
    from offline_raid import generate as generate_raid
    Path(work + "/admin/OfflineRaid.as").write_text(generate_raid(),encoding="utf-8")
    Path(work + "/admin/LocalRaidPanel.as").write_text(Path("scripts/LocalRaidPanel.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalDifficultyTouch.as").write_text(Path("scripts/LocalDifficultyTouch.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalClanPanel.as").write_text(Path("scripts/LocalClanPanel.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalCampaignResume.as").write_text(Path("scripts/LocalCampaignResume.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalBossMap.as").write_text(Path("scripts/LocalBossMap.as").read_text(encoding="utf-8"),encoding="utf-8")
    localRules=json.loads(Path("data/local_arena_economy.json").read_text(encoding="utf-8"))
    assert 0<localRules["daily_win_coins"]<=100 and 0<localRules["daily_win_limit"]<=10
    Path(work + "/admin/LocalArenaEconomy.as").write_text(Path("scripts/LocalArenaEconomy.as").read_text(encoding="utf-8").replace("__DAILY_COINS__",str(localRules["daily_win_coins"])).replace("__DAILY_LIMIT__",str(localRules["daily_win_limit"])),encoding="utf-8")
    Path(work + "/admin/LocalDaily.as").write_text(Path("scripts/LocalDaily.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalVS.as").write_text(Path("scripts/LocalVS.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/MechGraphics.as").write_text(Path("scripts/MechGraphics.as").read_text(encoding="utf-8"), encoding="utf-8")
    local = Path("scripts/LocalBase.as")""")
src = once(src, 'var gameData:Object=Object(getDefinitionByName(PKG+\"BMDataManager\")).getInstance();', 'var gameData:Object=Object(getDefinitionByName(PKG+\"BMDataManager\")).getInstance();\n            MechGraphics.applyPreferences(gameData);\n            LocalArenaEconomy.sync(gameData);\n            LocalDaily.maybeOpen();')
src = once(src, '        if (op>=11', """        if (op==15) { OfflineCatalog.install(menu); OfflineBosses.install(menu); return; }
        if (op==16) { saveLocal(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),"workshop"); return; }
        if (op==17) { MechGraphics.save(Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().stagePointer); return; }
        if (op==18) {
            if (p>0 && a>0) MechGraphics.prepareIcon(menu,Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().stagePointer);
            return;
        }
        if (op==19) { MechGraphics.smoothIcon(menu,Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().stagePointer); return; }
        if (op==20) { MechGraphics.refineColoredIcon(menu,Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().stagePointer,p==0); return; }
        if (op==27) { MechGraphics.prepareMech(menu,Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().stagePointer); return; }
        if (op==21) { MechGraphics.apply(menu.stage); return; }
        if (op==22) { LocalArena.enter(menu); return; }
        if (op==23) { LocalArenaMatch.begin(menu); return; }
        if (op==24) { LocalArenaMatch.prepare(menu,p); return; }
        if (op==25) { LocalArenaMatch.showQuit(); return; }
        if (op==26) { LocalArenaMatch.surrender(); return; }
        if (op==28) { LocalDaily.claim(menu); return; }
        if (op==29) { MechGraphics.savePreference(String(menu)); return; }
        if (op==30) { LocalRaidPanel.open(Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().screenMainMenu); return; }
        if (op==31) { LocalClanPanel.open(Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().screenMainMenu); return; }
        if (op==32) { LocalDifficultyTouch.install(menu,p); return; }
        if (op==33) { LocalClanPanel.createNative(menu); return; }
        if (op>=11""")
src = once(src, '    for start,end,body in sorted(edits,reverse=True):', r"""
    # Install before guest inventory deserialization, not on opening ADMIN.
    start,end,header,code,rest = method('BMDataManager','createItemsDataBaseLocally')
    field, = [i for i,v in names.items() if v[2]=='itemsDB_local']
    if not code.endswith(b'\x68'+game.enc(field)+b'\x47') or rest!=b'\x00':
        raise ValueError('Local DB initialization changed')
    init = b'\x60'+game.enc(cls)+b'\x24\x0f\xd0\x66'+game.enc(field)+b'\x4f'+game.enc(cls+2)+b'\x02'
    replace_method(start,end,header,code[:-1]+init+code[-1:],rest)
    # Keep weight/leg validation, comparison and the original completion callback.
    start,end,header,code,rest = method('BMScreenWorkshop','updateMech')
    queue = bytes.fromhex('110a000060862b66c43dd261cb7f')
    if code.count(queue)!=1 or rest!=b'\x00':
        raise ValueError('Workshop save branch changed')
    save = dispatch(16,0)
    replace_method(start,end,header,code.replace(queue,b'\x11'+len(save).to_bytes(3,'little')+save),rest)
    # Native reward recommendation directly equips a better item. The offline
    # socket's immediate acknowledgement arrives before its later pleaseWait,
    # leaving a modal forever and the equipped slot only in RAM. Save after
    # native weight/slot updates, skip only that server round trip and modal.
    start,end,header,code,rest=method('BMDataManager','equipSpecificItem')
    wait=bytes.fromhex('60832b265600d046c8390027d34fa0400560862b66e63c2c98a4024f975b01')
    if code.count(wait)!=1 or rest!=b'\x00' or names[8224][2]!='inventory_updateMechs' or names[11671][2]!='displayQuestionOrNotification':
        raise ValueError('Unexpected direct equip server wait')
    replace_method(start,end,header,code.replace(wait,dispatch(16,0)),rest)
    # LAB only: use native Arena screen without official server login.
    start,end,header,code,rest=method('BMScreenTransitionsManager','multiplayerLadderClicked')
    if len(code)!=145 or names[16358][2]!='openMultiplayerLadderSub':
        raise ValueError('Arena transition anchor changed')
    replace_method(start,end,header,bytes.fromhex('d030d02768d17fd02768c37fd04f')+game.enc(16358)+b'\x00\x47',rest)
    # The native screen has already initialized its artwork and handlers. Its
    # refresh path asks missing online-only managers before reaching the end.
    # Initialize only the local state and hide unavailable online controls.
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','refreshScreen')
    if len(code)!=1023 or not code.endswith(b'\x47'): raise ValueError('Arena screen anchor changed')
    # Keep the original one-time language setup and button HIT handlers.
    # The next native call starts the online winning-wall/skills/lobby path.
    prefix=code[:code.index(bytes.fromhex('d04ff35f00'))]
    assert prefix.startswith(bytes.fromhex('d030d066b15f12ca0200')) and prefix.endswith(bytes.fromhex('d04fc35f00'))
    prefix=prefix+bytes.fromhex('d02768b15f')  # _firstRefresh=false
    prefix=prefix[:7]+(len(prefix)-10).to_bytes(3,'little',signed=True)+prefix[10:]
    replace_method(start,end,header,prefix+dispatch(22,0)+b'\x47',b'\x00')
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','refreshPlayersInLobbyText')
    replace_method(start,end,header,b'\xd0\x30\x47',b'\x00')
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','onEnterFrameTrigger')
    replace_method(start,end,header,b'\xd0\x30\x47',b'\x00')
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','searchForBattleClicked')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(23,0)+b'\x47',rest)
    # Do not open network replay banners from this local lobby.
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','refreshSpecialOffers')
    replace_method(start,end,header,b'\xd0\x30\x47',b'\x00')
    # Stage local opponent data before native createPlayerData deserializes it.
    start,end,header,code,rest=method('BMDataManager','createPlayerData')
    pre=b'\x60'+game.enc(cls)+b'\x24\x18\xd0\xd1\x4f'+game.enc(cls+2)+b'\x03'
    assert code.startswith(b'\xd0\x30')
    replace_method(start,end,header,code[:2]+pre+code[2:],rest)
    # Keep native quit confirmation and cleanup. Arena only exposes quit
    # because the underlying local engine labels its game type tutorial-PVE.
    start,end,header,code,rest=method('BMScreenBattle','enableTopInterfaceButtons')
    assert code.endswith(b'\x47')
    replace_method(start,end,header,code[:-1]+dispatch(25,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenBattle','surrenderSuccess')
    assert code.startswith(b'\xd0\x30')
    replace_method(start,end,header,code[:2]+dispatch(26,0)+code[2:],rest)
    # AIR ships generalLibraryExt.swf in the APK. The mobile after-init
    # path instead tries an HTTP URL, unavailable in the offline package.
    # Use the original local pre-init asset chain, same path as generalLibrary.
    start,end,header,code,rest=method('BMExternalAssetsManager','shouldLoadGeneralLibraryExtensionAfterInit')
    assert code==bytes.fromhex('d0302648') and rest==b'\x00'
    replace_method(start,end,header,bytes.fromhex('d0302748'),rest)
    # The official raid requires a server. Open the single captured offline
    # practice panel instead; leave campaign mission state untouched.
    start,end,header,code,rest=method('BMScreenTransitionsManager','raidMenuClicked')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(30,0)+b'\x47',rest)
    # Offline roster, no official clan server transition.
    start,end,header,code,rest=method('BMScreenTransitionsManager','communityClanClicked')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(31,0)+b'\x47',rest)
    # The original call-to-action waits for a real multiplayer game, which
    # this offline APK deliberately never reports. Its arrow covers Clan.
    # Leave ordinary tutorial arrows intact; omit only this online nudge.
    start,end,header,code,rest=method('BMScreenMainMenu','refreshMultiplayerCallToActionTutorialArrow')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30\x47',rest)
    # Native clan name entry uses AIR's original input and mobile hit routing.
    start,end,header,code,rest=method('BMScreenClanCreate','createClicked')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(33,0)+b'\x47',rest)
    # Native mobile input routes through getTargetScreens. Clan creation is
    # now above the hangar, not above the original online search screen.
    start,end,header,code,rest=method('BMScreensManager','getTargetScreens')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    get=lambda n:next(i for i,v in names.items() if v[0]==7 and v[1]==1 and v[2]==n)
    def opened(n):return b'\xd0\x60'+game.enc(get(n))+b'\x46'+game.enc(get('isScreenOpened'))+b'\x01'
    target=b'\x60'+game.enc(get('SCR_CLAN_CREATE'))+b'\x56\x01\x48'
    for n in ('SCR_CONFIRMATION','SCR_LOAD_EXTERNAL_LIBRARY','SCR_LOST_CONNECTION','SCR_SUPPORT_TICKET','SCR_RECONNECTING','SCR_DEBUGGER'):
        target=opened(n)+game.jump(len(target),0x11)+target
    target=opened('SCR_CLAN_CREATE')+game.jump(len(target),0x12)+target
    replace_method(start,end,header,code[:2]+target+code[2:],rest)
    # Keep native difficulty selection and chapter requirements; route taps
    # on the opened panel before the world-map drag surface can consume them.
    start,end,header,code,rest=method('BMScreenMissionDifficulty','show')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    assert names[14613][2]=='_startX' and code.count(b'\xd0\x66'+game.enc(14613))==1
    touch=b'\x60'+game.enc(cls)+b'\x24\x20\xd0\xd0\x66'+game.enc(14613)+b'\x4f'+game.enc(cls+2)+b'\x03'
    replace_method(start,end,header,code[:-1]+touch+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenDailyLoginStreakBonus','mouseHitAreaClickedSub')
    assert code.startswith(b'\xd0\x30')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(28,0)+b'\x47',rest)
    # The captured calendar is a Dictionary, not an Array. Its native
    # description reads .length (undefined); the exact capture has 21 days.
    start,end,header,code,rest=method('BMScreenDailyLoginStreakBonus','languageUpdate')
    length=bytes.fromhex('60852b66843766d4b701')
    if code.count(length)!=1 or rest!=b'\x00' or names[7044][2]!='dailyLoginStreakData' or names[23508][2]!='length':
        raise ValueError('Native calendar description changed')
    replace_method(start,end,header,code.replace(length,game.pad(b'\x24\x15',len(length))),rest)
    # Persist original visual toggles after their native profile setter.
    start,end,header,code,rest=method('BMScreenProfileOptions','refreshGameSettings')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47')
    pref=b'\x60'+game.enc(cls)+b'\x24\x1d\xd1\x4f'+game.enc(cls+2)+b'\x02'
    replace_method(start,end,header,code[:-1]+pref+b'\x47',rest)
    # Keep the native graphics setting effective after new assets load.
    # Only remove the permanent LOW assignment: the original temporary
    # low/medium draw operations and all bitmap caches remain untouched.
    start,end,header,code,rest=method('BMExternalAssetsManager','finalizeAsset')
    low = b'\x60'+game.enc(1246)+b'\x66'+game.enc(3243)+b'\x60'+game.enc(21169)+b'\x66'+game.enc(21170)+b'\x61'+game.enc(21168)
    if code.count(low)!=2: raise ValueError('Graphics quality anchor changed')
    offset=code.rindex(low)
    replace_method(start,end,header,code[:offset]+b'\x02'*len(low)+code[offset+len(low):],rest)

    # Restore the chosen setting before AIR creates the first cached UI
    # symbols, not only when the main menu's ADMIN timer eventually starts.
    start,end,header,code,rest=method('BMClient','addedToStage')
    startup=bytes.fromhex('60de0966ab1960b1a50166b2a50161b0a501')
    if len(code)!=276 or code.count(startup)!=1 or rest!=b'\x00':
        raise ValueError('Native startup quality anchor changed')
    replace_method(start,end,header,code.replace(startup,startup+dispatch(21,0)),rest)

    # Native profile/battle settings already contain both quality-button
    # sizers, labels and handlers. Disable ONLY the mobile-hiding checks
    # for them; initialize these two controls with their normal direct
    # mouse-click callbacks. Other mobile settings and routing stay intact.
    mobile=b'\x60'+game.enc(5509)+b'\x66'+game.enc(6746)
    forced_false=b'\x27'+b'\x02'*(len(mobile)-1)
    def fixed(code,pos,old,new):
        if len(old)!=len(new) or code[pos:pos+len(old)]!=old:
            raise ValueError('Native quality option anchor changed at '+str(pos))
        return code[:pos]+new+code[pos+len(old):]
    for owner,positions,locals_ in [
        ('BMScreenProfileOptions',(82,593,631,668),(7,8)),
        ('BMScreenBattleOptions',(68,588,629,666),(6,7)),
    ]:
        start,end,header,code,rest=method(owner,'refreshScreen')
        for pos in positions: code=fixed(code,pos,mobile,forced_false)
        # Keep the quality +/- function locals in the mobile branch.
        for pos,local in zip((548,553),locals_):
            old=bytes([0x20,0x80,0x08,0x63,local])
            code=fixed(code,pos,old,b'\x02'*len(old))
        replace_method(start,end,header,code,rest)
        start,end,header,code,rest=method(owner,'refreshButtons')
        replace_method(start,end,header,fixed(code,2,mobile,forced_false),rest)
        start,end,header,code,rest=method(owner,'refreshQualityText')
        code=fixed(code,5,mobile,forced_false)
        if owner=='BMScreenProfileOptions':
            # Fix the existing erroneous HIGH label in the medium/low cases.
            strings=game.string_ids(abc)
            for pos,level in [(58,'medium'),(76,'low')]:
                code=fixed(code,pos,b'\x2c'+game.enc(strings['high']),b'\x2c'+game.enc(strings[level]))
        replace_method(start,end,header,code,rest)
        if owner=='BMScreenProfileOptions':
            start,end,header,code,rest=method(owner,'languageUpdate')
            replace_method(start,end,header,fixed(code,362,mobile,forced_false),rest)
        # Save the real stage quality after either original click handler.
        for name in ('qualityMinusClicked','qualityPlusClicked'):
            start,end,header,code,rest=method(owner,name)
            if not code.endswith(b'\x47') or rest!=b'\x00':
                raise ValueError('Native quality click handler changed: '+name)
            replace_method(start,end,header,code[:-1]+dispatch(17,0)+code[-1:],rest)
    print("Native graphics setting: profile + battle quality buttons, local save")
    # The original colorItemGrp accepts a high-quality flag. Only the item
    # icons should use this native branch; the actual mech and drone use
    # the old false/default path (temporarily LOW). Respect the current
    # setting in the true branch instead of forcing MEDIUM.
    start,end,header,code,rest=method('BMDataManager','colorItemGrp')
    medium=b'\x60'+game.enc(1246)+b'\x66'+game.enc(3243)+b'\x60'+game.enc(21169)+b'\x66'+game.enc(21758)+b'\x61'+game.enc(21168)
    if code.count(medium)!=1: raise ValueError('Native icon quality branch changed')
    code=code.replace(medium,b'\x02'*len(medium))
    # The mobile color branch creates its own gpuImage AFTER thumbnail init.
    # Run HIGH refinement after native addChild/cache assignment, while all
    # native color/camo layers are still present. No full-mech false calls.
    native_cache=bytes.fromhex('d1d16691aa014f91960101d12cd6b9025d8198014a819801006193a901d12661b1a301')
    if code.count(native_cache)!=1 or rest!=b'\x00':
        raise ValueError('Native colored thumbnail GPU cache changed')
    at=code.index(native_cache); resume=at+4
    refine=b'\x60'+game.enc(cls)+b'\x24\x14\xd1\xd3\x4f'+game.enc(cls+2)+b'\x03'
    restore=bytes.fromhex('60de0966ab19620461b0a501')
    assert code[at+len(native_cache):at+len(native_cache)+len(restore)]==restore
    tail=native_cache+restore+refine
    code=(code[:at]+game.pad(game.jump(len(code)-resume)+b'\x09',len(native_cache))+
          code[at+len(native_cache):]+tail+game.jump(resume-len(code)-len(tail)-4))
    replace_method(start,end,header,code,rest)

    # Replace each straight-line icon color call with the original call
    # plus its optional true argument. Redirect to a labelled tail, so
    # existing switch/branch offsets and the original arguments are retained.
    call=bytes.fromhex('4fce3902')
    def high_color_call(code, args_hex):
        args=bytes.fromhex(args_hex)
        old=args+call
        if code.count(old)!=1: raise ValueError('Icon color call changed: '+args_hex)
        first=code.index(old);last=first+len(old)
        new=args+b'\x26'+call[:-1]+b'\x03'
        resume=first+4
        return (code[:first]+game.pad(game.jump(len(code)-resume)+b'\x09',len(old))+
                code[last:]+new+game.jump(resume-len(code)-len(new)-4))
    for name,args_list in [
        ('createInventoryTileListItem2Sub',['d062106213']),
        ('createInventoryTileListItem',['d0620c620a66ed0b','d0620cd0d066a236d146aa3902']),
        ('createItem_basedOnPlayerItemID',['d062096215']),
        ('itemGrpLoaded',['d0d36204']),
        ('createItemTileListItem',['d0620bd3']),
    ]:
        start,end,header,code,rest=method('BMDataManager',name)
        if rest!=b'\x00': raise ValueError('Icon source exception table changed')
        for args in args_list: code=high_color_call(code,args)
        if name=='itemGrpLoaded':
            # Real duplicate-loaded picture replaces the placeholder.
            if not code.startswith(b'\xd0\x30'): raise ValueError('Icon loader changed')
            prep=b'\x60'+game.enc(cls)+b'\x24\x12\xd1\x24\x01\x24\x01\x4f'+game.enc(cls+2)+b'\x04'
            code=code[:2]+prep+code[2:]
        header[0]+=1
        replace_method(start,end,header,code,rest)

    # All actual mech BMItem.initialize calls use width=height=0.
    # Limit optional HIGH native cache adjustment to positive-size icons.
    start,end,header,code,rest=method('BMItem','initialize')
    if not code.startswith(b'\xd0\x30') or rest!=b'\x00': raise ValueError('Thumbnail initialization changed')
    prep=b'\x60'+game.enc(cls)+b'\x24\x12\x62\x04\xd2\xd3\x4f'+game.enc(cls+2)+b'\x04'
    replace_method(start,end,header,code[:2]+prep+code[2:],rest)
    # The original reward card/helper thumbnails create explicit Bitmaps;
    # choose their native smoothing flag only on HIGH.
    for name,field in [('convertMeIntoBitmap','itemGlobalBitmap'),('createAssetsBitmap','assetsBitmap')]:
        start,end,header,code,rest=method('BMItem',name)
        if not code.endswith(b'\x47') or rest!=b'\x00': raise ValueError('Icon bitmap method changed')
        idx,=[i for i,v in names.items() if v[2]==field and b'\xd0\x66'+game.enc(i) in code]
        smooth=b'\x60'+game.enc(cls)+b'\x24\x13\xd0\x66'+game.enc(idx)+b'\x4f'+game.enc(cls+2)+b'\x02'
        replace_method(start,end,header,code[:-1]+smooth+code[-1:],rest)
    # Full native mech art: set the cached vector density after the original
    # equipment construction, without changing its layout or animations.
    start,end,header,code,rest=method('BMMechView','buildItems')
    assert code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(27,0)+b'\x47',rest)
    print("Native quality: thumbnails and original mech art follow HIGH")
    for start,end,body in sorted(edits,reverse=True):""")
# Перехват скрытых ошибок игры (scripts/AdminErrors.as).
ui = once(ui, 'if (!st) return;', 'if (!st) return; MechGraphics.apply(st);')
ui = once(ui, 'st.addChild(button);',
          'st.addChild(button); watch(); if (toast && toast.parent) st.addChild(toast);')
errors = Path('scripts/AdminErrors.as').read_text(encoding='utf-8')
# Номер сборки на экране берётся из patches/rebuild.txt: по нему видно, обновилась ли игра.
build = Path('patches/rebuild.txt').read_text(encoding='utf-8').split()[-1]
if errors.count('__BUILD__') != 1 or not build.isdigit():
    raise ValueError('Не подставлен номер сборки')
ui = errors.replace('__BUILD__', build) + ui
print('номер на экране: v' + build)
start = src.index('    private var timer:Timer')
end = src.index("\n'''\n\n\ndef compile_admin")
src = src[:start] + ui + src[end:]
exec(compile(src, 'scripts/fix_admin.py', 'exec'),
     {'__name__': '__main__', 'once': once, 'apk_factory': apk_factory})
print('ADMIN, магазин и фабрика используют ItemCache; старый пул не выдаётся')

# Мастерская как в оригинале: возвращаем тела методов, изменённые patch_code.drop_fix
# и patch_trace.py. Их нельзя просто не запускать: local_campaign.py сверяет отпечаток.
# Патчи только дописывают пулы констант, поэтому оригинальные тела остаются верными.
import local_campaign as game  # путь tools добавил fix_admin.py

METHODS = ['onInventoryItemDown', 'dragItem', 'dropItemAtClosestEquipment', 'equipItem',
           'refreshAfterEquip', 'onInventoryItemUp', 'onSlotUp', 'onMechItemHitAreaUp',
           'onDragItemHitAreaUp', 'onDragMouseLeave', 'stopDraggingItem']


def game_abc(tags):
    for tag, _, data in tags:
        if tag == 82:
            at = data.index(b'\0', 4) + 1
            if 'BMScreenWorkshop' in game.parse(data[at:])[1]:
                return data, at
    raise ValueError('Не найден код мастерской')


path = Path(game.OUT_SWF)
data, at = game_abc(game.read_swf('raw_assets/bmmClientCC.swf')[2])
original = data[at:]
_, old_classes, old_bodies = game.parse(original)
version, head, tags = game.read_swf(str(path))
target, at = game_abc(tags)
abc = target[at:]
_, classes, bodies = game.parse(abc)
edits = []
for name in METHODS:
    old_start, old_end, _ = old_bodies[old_classes['BMScreenWorkshop'][name][1]]
    new_start, new_end, _ = bodies[classes['BMScreenWorkshop'][name][1]]
    if abc[new_start:new_end] != original[old_start:old_end]:
        edits.append((new_start, new_end, original[old_start:old_end]))
workshop_edits=len(edits)
# Campaign bosses: use captured profiles if available, otherwise leave the
# prior local fallback intact. Both hooks are APK-only.
names=game.parse(abc)[0]
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert [names[admin+i][2] for i in (4,5)]==['campaignBoss','bossColor']
def rewrite(owner,method,transform):
    start,end,header=bodies[classes[owner][method][1]]
    r=game.Reader(abc,start);r.many(4);size=r.u()
    code=abc[r.p:r.p+size];rest=abc[r.p+size:end]
    assert rest==b'\x00' and code.startswith(b'\xd0\x30')
    code=transform(code)
    header[0]=max(header[0],6)
    edits.append((start,end,b''.join(map(game.enc,header))+game.enc(len(code))+code+rest))
# Call returns null for an unavailable boss. Retain the old fallback then.
find=b'\x60'+game.enc(admin)+b'\xd1\xd2\xd3\x62\x04\x46'+game.enc(admin+4)+b'\x04'
find+=b'\x2a\x20'+game.jump(1,0x13)+b'\x48\x29'
rewrite('BMSinglePlayerManager','getMissionBossData',lambda code:code[:2]+find+code[2:])
old_color=game.Reader(original,old_bodies[old_classes['BMWorldMapBossData']['getColor'][1]][0])
color_size=old_color.many(5)[-1]
color_code=original[old_color.p:old_color.p+color_size]
name,=[i for i,v in names.items() if v[0]==7 and v[2]=='name' and b'\x66'+game.enc(i) in color_code]
rewrite('BMWorldMapBossData','getColor',lambda code:code[:2]+b'\x60'+game.enc(admin)+b'\xd0\x66'+game.enc(name)+b'\x46'+game.enc(admin+5)+b'\x01\x48')
assert names[admin+7][2]=='tryCampaignOpponent'
# Try the native, validated local procedural generator before the legacy
# campaign fallback resets/creates the opponent inventory.
find_opponent=b'\x60'+game.enc(admin)+b'\xd0\xd1\xd2\x46'+game.enc(admin+7)+b'\x03\x12\x01\x00\x00\x47'
rewrite('BMDataManager','createComputerOpponentInventoryLocally',lambda code:code[:2]+find_opponent+code[2:])
assert names[admin+8][2]=='wrapLocalVS'
def wrap_vs(code):
    # Original assignment: this._startPVEBattleFunction=param1.
    field,=[i for i,v in names.items() if v[2]=='_startPVEBattleFunction' and b'\x68'+game.enc(i) in code]
    assert code == b'\xd0\x30\xd0\xd1\x68'+game.enc(field)+b'\x47'
    return code[:3]+b'\x60'+game.enc(admin)+b'\xd0\xd1\x46'+game.enc(admin+8)+b'\x02\x80'+game.enc(function_type)+code[4:]
function_type,=[i for i,v in names.items() if v[0]==7 and v[2]=='Function']
rewrite('BMScreenVS','addStartPVEBattleFunction',wrap_vs)
# A skipped/completed tutorial must not grant the two original legacy reward
# items after unrelated first/second regular campaign battles. Real tutorial
# grants remain untouched. Clear only these native pending flags on cleanup.
def no_late_tutorial_grants(code):
    assert names[5518][2]=='tutorialM' and names[8629][2]=='isTutorialActive'
    assert names[10589][2]=='_giveTutorialItemAfterBattle1' and names[10590][2]=='_giveTutorialItemAfterBattle2'
    assert bytes.fromhex('d02768dd52d02768de52') in code
    clear=bytes.fromhex('d02768dd52d02768de52')
    guard=bytes.fromhex('608e2b46b54300')+game.jump(len(clear),0x11)+clear
    return code[:2]+guard+code[2:]
rewrite('BMScreenBattle','cleanBattle',no_late_tutorial_grants)


assert [names[admin+i][2] for i in [9,10]]==['finishArenaLocal','returnArenaLobby']
assert names[10503][2]=='_battleResult'
finish=b'\x60'+game.enc(admin)+b'\xd0\xd0\x66'+game.enc(10503)+b'\x46'+game.enc(admin+9)+b'\x02\x12\x01\x00\x00\x47'
rewrite('BMScreenBattle','finishBattleVSComputerLocally',lambda code:code[:2]+finish+code[2:])
ret=b'\x60'+game.enc(admin)+b'\xd0\x46'+game.enc(admin+10)+b'\x01\x12\x01\x00\x00\x47'
rewrite('BMDataManager','battle_afterBattleFunctions',lambda code:code[:2]+ret+code[2:])
assert names[admin+11][2]=='continueArenaResult'
continue_local=b'\x60'+game.enc(admin)+b'\xd0\x46'+game.enc(admin+11)+b'\x01\x12\x01\x00\x00\x47'
rewrite('BMScreenBattleResult','doContinue',lambda code:code[:2]+continue_local+code[2:])
assert names[admin+12][2]=='upgradeLocalArenaSkill'
rewrite('BMPlayerSkillsManager','upgradeSkill',lambda code:b'\xd0\x30\x60'+game.enc(admin)+b'\xd1\xd2\x4f'+game.enc(admin+12)+b'\x02\x47')
assert [names[admin+i][2] for i in [13,14]]==['resumeLocalCampaign','recordLocalCampaign']
resume=b'\x60'+game.enc(admin)+b'\xd0\x46'+game.enc(admin+13)+b'\x01\x12\x01\x00\x00\x47'
rewrite('BMScreenMainMenu','onCampaignButtonHitSub',lambda code:code[:2]+resume+code[2:])

for first, last, body in sorted(edits, reverse=True):
    abc = abc[:first] + body + abc[last:]
game.parse(abc)
parts = [head]
for tag, whole, data in tags:
    if data is target:
        data = data[:at] + abc
        whole = struct.pack('<HI', (82 << 6) | 63, len(data)) + data
    parts.append(whole)
body = b''.join(parts)
path.write_bytes(b'CWS' + bytes([version]) + struct.pack('<I', len(body) + 8) + zlib.compress(body, 9))
print('мастерская: возвращено оригинальных методов', workshop_edits)
print('боссы: оригинальные записи с безопасным локальным fallback',2)
print('кампания: нативный процедурный генератор с сохранением fallback',len(edits)-workshop_edits-2)
