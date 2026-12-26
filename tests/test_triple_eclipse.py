"""Verify the admin-exclusive fictional item and exact native SWF integration."""
import base64, json, re, sys, zlib
from pathlib import Path
sys.path[:0]=[str(Path('scripts').resolve()),str(Path('tools').resolve())]
import triple_eclipse as t, offline_catalog as c, local_campaign as g
records=t.records(); by={r['itemID']:r for r in records}
assert len(by)==91 and set(by)==set(range(60000,60091))
assert c.decode(c.encode(records))==records
for i,r in by.items():
    assert r['chainID']==60000 and r['fullName']=='Triple Eclipse'
    assert r['upgradeToItemID']==(i+1 if i<60090 else -1)
    assert (r['type'],r['subType'],r['damageType'])==('topWeapon','physical',1)
    assert (r['weight'],r['rangeBase'],r['rangeAddon'],r['costHeat'],r['costEnergy'],r['resist1'],r['uses'])==(69,2,4,55,35,12,2)
    assert (r["rangeBase"]+1,r["rangeBase"]+r["rangeAddon"])==(3,6)
    # Native battle range is inclusive, calculated from attacker step +/-1.
    for distance in range(1,10):
        assert (r["rangeBase"] <= distance-1 <= r["rangeBase"]+r["rangeAddon"]-1)==(3<=distance<=6)
    assert r['_grp']==('topTripleEclipseD' if i<60040 else 'topTripleEclipseE')
    assert r['animation']=='tripleEclipseBeam' and not r['isDeprecated'] and not r['isInShop']
    if i<60090:
        n=by[i+1]; assert n['damageBase']>=r['damageBase'] and n['damageBase']+n['damageAddon']>=r['damageBase']+r['damageAddon']
for i,lo,hi in [(60000,150,200),(60039,200,270),(60040,205,275),(60089,290,385),(60090,350,490)]:
    r=by[i]; assert (r['damageBase'],r['damageBase']+r['damageAddon'])==(lo,hi)
    assert i in t.ADMIN
assert t.ADMIN==[60000,60039,60040,60089,60090]
original,_,admin=c.catalog(); assert set(by).isdisjoint(r['itemID'] for r in original)
assert set(by).isdisjoint(admin) and set(by).isdisjoint(c.native_ids())
free,premium,factory=c.drop_pools(original)
assert all(set(by).isdisjoint(p) for p in (free,premium,*factory[1:]))
# The local Arena mirror replaces custom equipment with the matching original
# tier/level physical top weapon, never weakens strict external ghost validation.
mirror=t.mirror_ids()
original_by={r['itemID']:r for r in original}
assert len(mirror)==len(set(mirror))==91 and set(mirror).isdisjoint(by)
for custom,mirror_id in zip(records,mirror):
    native=original_by[mirror_id]
    assert native['fullName']=='Spartan Carnage' and native['type']=='topWeapon'
    assert native['damageType']==1 and not native['isDeprecated']
    assert native['specialStatus']==custom['specialStatus'] and native['displayLevel']==custom['displayLevel']
    assert native['weight']==51 and native['weight']<=custom['weight']
ghost=Path('scripts/LocalArenaGhost.as').read_text()
match=Path('scripts/LocalArenaMatch.as').read_text()
assert 'selectedMech(dm,mechNo,nick,false)' in ghost
assert 'selectedMech(dm,mechNo,"Local mirror",true)' in ghost
assert 'if(mirror && TripleEclipse.isCustom(id))' in ghost
assert 'id=TripleEclipse.localMirrorSubstitute(dm,id)' in ghost
assert '(!OfflineCatalog.imported(id) && !OfflineCatalog.nativeItem(id))' in ghost
assert 'weight>dm.weightMax' in ghost and 'LocalArenaBots.choose(dm,slot' in match and 'choose(dm,1)' in match
assert '!OfflineCatalog.imported(id)' in Path('scripts/LocalArenaBots.as').read_text()
assert 'LocalArenaGhost.validate(dm,JSON.stringify(ghost))' in match
src=t.generate()
assert json.loads(re.search(r'MIRROR_IDS:Array=(.*?);',src).group(1))==mirror
assert 'OfflineCatalog.imported(replacement)' in src
assert 'substitute.weight>player.weight' in src

assert c.decode(zlib.decompress(base64.b64decode(re.search(r'new loaderType\("([^"]+)"\)',src).group(1))))==records
assert 'forbidden[part.itemID]=true;' in src and 'if(isCustom(bucket[i])) bucket.splice(i,1)' in src
assert 'copy.effectShape="beamYellow2"' in src and 'animation.tripleEclipseBeam=copy' in src
assert 'if(!isCustom(part.itemID)) result.push(part)' in src
wrapper=Path('scripts/fix_admin_ui.py').read_text()
admin=Path('scripts/AdminUI.as').read_text()
assert 'OfflineCatalog.imported(d.itemID)&&!TripleEclipse.admin(d.itemID)' in admin
assert 'd.displayLevel!=maxLevels[groupKey(d)] && !TripleEclipse.admin(d.itemID)' in admin
touch=Path('scripts/LocalUpgradeResult.as').read_text()
assert 'SCR_HANGER_TRANSFORM_COMPLETE' in touch and 'SCR_HANGER_BOOST_COMPLETE' in touch
assert 'dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.runAsMobile' in touch
assert 'modal.backClicked();' in touch and 'b.isEnabled()' in touch
assert 'event.stopImmediatePropagation()' in touch and 'bounds.contains(event.stageX,event.stageY)' in touch
assert 'sm.disableNextClickForMobile=false' in touch

assert 'TripleEclipse.install(menu[0],menu[1],menu[2])' in wrapper
assert 'TripleEclipse.removeFromOpponentPools(menu)' in wrapper
for n in 'DE':
    art=Path('scripts/triple_eclipse/topTripleEclipse'+n+'.as').read_text()
    assert all(('mcFire'+str(i)+'=marker') in art for i in [1,2,3])
    assert 'mcTorso=marker' in art and 'public var itemGfx:MovieClip' in art
    mask=Path('scripts/triple_eclipse/topTripleEclipse'+n+'_mask.as').read_text()
    assert 'GraphicsPathWinding.EVEN_ODD' in mask and 'graphics.drawPath' in mask
    assert 'drawRect' not in mask
    masksvg=Path('scripts/triple_eclipse/topTripleEclipse'+n+'_mask.svg').read_text()
    assert 'fill-rule="evenodd"' in masksvg and masksvg.count('M ')>=7
    assert 'topTripleEclipse'+n+'_mask' in src

if len(sys.argv)>1:
    tags=g.read_swf(sys.argv[1])[2]
    all_classes=set()
    for ctag,_,d in tags:
        if ctag==82:
            a=d[d.index(b'\0',4)+1:]; names,classes,bodies=g.parse(a)
            all_classes.update(classes)
            if 'TripleEclipse' in classes:
                compiled_payload=re.search(r'new loaderType\("([^"]+)"\)',src).group(1)
                assert compiled_payload in g.string_ids(a), "Compiled custom payload differs from records"
                assert "localMirrorSubstitute" in {v[2] for v in names.values()} and "localMirror" in {v[2] for v in names.values()}
            if 'BMDataManager' in classes: game_abc=a
    assert {'TripleEclipse','topTripleEclipseD','topTripleEclipseE','topTripleEclipseD_mask','topTripleEclipseE_mask','MechAdmin'}<=all_classes
    names,classes,bodies=g.parse(game_abc)
    admin_name,= [i for i,v in names.items() if v[2]=='MechAdmin']
    assert [names[admin_name+i][2] for i in [15,16]]==['tripleNoop','tripleFilteredBonus']
    assert [names[admin_name+i][2] for i in [17,18]]==['localUpgradeTarget','localUpgradeClick']
    def method(owner,name):
        a,b,h=bodies[classes[owner][name][1]]; r=g.Reader(game_abc,a);r.many(4);n=r.u();return game_abc[r.p:r.p+n]
    # Fix server-only mech builds for local guest without touching real
    # online behavior, saved build parsing, or current player inventory.
    dm=bytes.fromhex('d066ef0d')
    def prop(name):
        return next(i for i,v in names.items() if v[0]==7 and v[2]==name)
    guard=dm+b'\x66'+g.enc(prop('player1PlayerID'))+dm+b'\x66'+g.enc(prop('LOCAL_PLAYER_ID'))+g.jump(2,0x14)+b'\x27\x48'
    build_gate=method('BMMechBuildsManager','isEnabled')
    assert build_gate.startswith(b'\xd0\x30'+guard)
    assert b'\x46'+g.enc(admin_name+17)+b'\x01' in method('BMScreensManager','getTargetScreens')[:35]
    assert b'\x46'+g.enc(admin_name+18)+b'\x02' in method('BMScreensManager','mouseClickDetector')[:35]
    for owner in ('BMScreenHangerTransformComplete','BMScreenHangerBoostComplete'):
        result_close=method(owner,'backClicked')
        assert result_close.endswith(b'\x4f'+g.enc(prop('removeScreen'))+b'\x02\x47')
        assert b'\x66'+g.enc(prop('player1PlayerID')) in result_close
        assert b'\x66'+g.enc(prop('LOCAL_PLAYER_ID')) in result_close
    init=method('BMDataManager','createItemsDataBaseLocally'); assert b'\x24\x2e' in init and b'\x56\x03' in init
    cat=method('BMDataManager','createTierAndPowerRatingBasedData'); assert b'\x24\x2f' in cat
    bonus=method('BMDataManager','getBonusItems'); assert b'\x46'+g.enc(admin_name+16)+b'\x01' in bonus
    beam=method('BMEffecstManager','createFireBeam')
    assert beam.startswith(b'\xd0\x30\xd2\x2c')
    assert b'\x27\x63\x05' in beam
    for i in [10,11]:
        assert b'\x60'+g.enc(admin_name)+b'\x66'+g.enc(admin_name+15)+b'\x63'+bytes([i]) in beam
    # Compare complete original beam effect class: untouched native timing, art,
    # hit callback and sound lifecycle. Only manager call setup differs.
    for ctag,_,d in g.read_swf('raw_assets/bmmClientCC.swf')[2]:
        if ctag==82:
            a=d[d.index(b'\0',4)+1:];_,cc,bb=g.parse(a)
            if 'BMEffectFireBeam' in cc: break
    def orig(owner,name):
        x,y,h=bb[cc[owner][name][1]];r=g.Reader(a,x);r.many(4);n=r.u();return a[r.p:r.p+n]
    assert build_gate[2+len(guard):]==orig('BMMechBuildsManager','isEnabled')[2:]
    for owner in ('BMScreenHangerTransformComplete','BMScreenHangerBoostComplete'):
        for name in ('onUpgradeSuccess','onAnimComplete'):
            assert method(owner,name)==orig(owner,name),name
    assert method('BMScreenHangerUpgrade','onUpgradeComplete')==orig('BMScreenHangerUpgrade','onUpgradeComplete')

    for owner,name in [('BMMechBuildsManager','parseData'),('BMMechBuildsManager','createLocalBuildsDataIfNeeded'),
                       ('BMMechBuildData','buildMechStructuresFromArray'),('BMDataManager','getPlayerItemData')]:
        assert method(owner,name)==orig(owner,name),name
    for name in ['initialize','runFrame','removeMe']:
        assert method('BMEffectFireBeam',name)==orig('BMEffectFireBeam',name),name
    assert beam.endswith(orig('BMEffecstManager','createFireBeam')[2:])
    # Exactly four native getlex/getproperty pairs become cached-class
    # getlocal/getproperty pairs. One entry prefix, no relocated branches.
    native=bytes.fromhex('60852b66ef38')
    original=orig('BMScreenBattleInterfaceBottom','refreshInterfaceType')
    actual=method('BMScreenBattleInterfaceBottom','refreshInterfaceType')
    assert original.count(native)==4
    x,y,original_header=bb[cc['BMScreenBattleInterfaceBottom']['refreshInterfaceType'][1]]
    # Conservative raw-byte scan: checks all true AVM2 branch opcodes plus
    # any operand bytes coincidentally resembling them. No true or potential
    # branch/switch target enters the original pushscope prologue.
    for i in range(len(original)-3):
        if 0x0c<=original[i]<=0x1a:
            target=i+4+int.from_bytes(original[i+1:i+4],'little',signed=True)
            assert target not in (0,1)
        if original[i]==0x1b:
            try:
                rr=g.Reader(original,i+4);count=rr.u()
                if count>len(original):continue
                offsets=[original[i+1:i+4]]+[original[rr.p+j*3:rr.p+(j+1)*3] for j in range(count+1) if rr.p+(j+1)*3<=len(original)]
                assert all(i+int.from_bytes(v,'little',signed=True) not in (0,1) for v in offsets)
            except (IndexError,ValueError):pass
    extra=original_header[1]
    hook=b'\x62'+g.enc(extra)+b'\x66'+g.enc(admin_name+19)
    prefix=b'\x60'+g.enc(admin_name)+b'\x63'+g.enc(extra)
    assert len(hook)==len(native) and actual.count(hook)==4 and actual.count(native)==0
    assert actual==original[:2]+prefix+original[2:].replace(native,hook)
    assert method('BMDataManager','playingVSComputer')==orig('BMDataManager','playingVSComputer')

print('Triple Eclipse: records, exact stats, native chain, original loot isolation, compiled vector linkage, sole primary beam callbacks passed.')
