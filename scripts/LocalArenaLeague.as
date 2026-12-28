package {
import flash.display.Sprite;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;

// A local simulated ranking table, never an official leaderboard.
// Rival records include actual guest results and aggregate local simulation.
public class LocalArenaLeague {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const NAMES:Array=["Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite"];
    private static var panel:Sprite;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function bound(v:Number):int {return Math.max(1,Math.min(125,int(v)));}
    private static const BOTS_PER_RANK:int=6;
    // Local roster: 158 backwards-compatible stored identities + 4,842
    // virtual identities. Bounded aggregate local background results only; no online users or timers.
    public static const BOT_COUNT:int=5000;
    private static const FIRST_VIRTUAL:int=158;
    private static const VIRTUAL_COUNT:int=4842;
    // Rank 1 through 25. Together with the six old rows/rank and the eight
    // movable legacy identities this starts near 250 / 1850 / 2900 by bands.
    private static const VIRTUAL_COUNTS:Array=[14,24,39,59,84,104,119,134,149,164,179,194,219,244,284,214,224,234,254,274,294,314,334,344,346];
    private static const HANDLE_A:Array=["aero","arvi","avra","azu","brex","calu","ceru","davi","deru","drae","eiro","elvi","enra","fayo","firu","gaio","gavo","geli","haku","halu","izei","jalu","jori","kavi","kero","kivo","lani","lero","lezu","lumi","maro","mezu","navi","nelo","niru","orvi","osku","quari","ralu","ravo","rezi","rilo","saku","savu","sevi","sila","sori","taku","tavi","tezu","toro","tuli","urvi","vajo","veko","walu","xari","yalo","yori","zaku","zavi","zevi","ashen","amber","bronze","cobalt","crimson","dusk","ember","frost","lunar","nova"];
    private static const HANDLE_B:Array=["arc","anchor","aurora","beacon","blade","bolt","candle","cinder","comet","crest","drift","echo","fern","finch","flare","forge","fox","glider","glyph","harrier","hawk","heron","hound","iris","kite","lantern","lark","lynx","moth","moss","otter","owl","petal","pike","pulse","quartz","reed","rift","rune","shard","shell","spark","swift","thorn","tide","vale","wisp","wolf","bruma","cielo","cobre","costa","cristal","duna","eco","faro","fuego","hielo","isla","lago","llama","luz","monte","niebla","noche","nube","olas","oro","piedra","plata","rayo"];
    private static function virtualKey(seed:int):String {
        var slot:int=((seed-FIRST_VIRTUAL)*97)%VIRTUAL_COUNT;
        var left:String=HANDLE_A[int(slot/HANDLE_B.length)],right:String=HANDLE_B[slot%HANDLE_B.length];
        var style:int=slot%4;
        if(style==0||style==2)left=left.charAt(0).toUpperCase()+left.substr(1);
        if(style==2||style==3)right=right.charAt(0).toUpperCase()+right.substr(1);
        return left+(style<2?"_":"-")+right;
    }
    private static function virtualSeed(key:String):int {
        if(!key)return -1;
        var bits:Array=key.toLowerCase().split(/[-_]/);
        if(bits.length!=2)return -1;
        var a:int=HANDLE_A.indexOf(bits[0]),b:int=HANDLE_B.indexOf(bits[1]);
        if(a<0||b<0)return -1;
        var slot:int=a*HANDLE_B.length+b;
        if(slot>=VIRTUAL_COUNT)return -1;
        // 4243 is the multiplicative inverse of 97 modulo 4842.
        var seed:int=FIRST_VIRTUAL+(slot*4243)%VIRTUAL_COUNT;
        return virtualKey(seed)==key?seed:-1;
    }
    private static function virtualRow(dm:Object,seed:int,rank:int):Object {
        var lo:uint=dm.getLadderProgressBaseByRank(rank),hi:uint=dm.getLadderProgressMaxByRank(rank);
        if(lo<1||hi>125||lo>hi||dm.getLadderRankByProgress(lo)!=rank||dm.getLadderRankByProgress(hi)!=rank)return null;
        var row:Object={progress:lo+(seed*13+17)%(hi-lo+1),wins:0,losses:0,streak:0,seed:seed};
        row.level=levelFor(row);return row;
    }
    private static function virtualRank(seed:int):int {
        var remaining:int=seed-FIRST_VIRTUAL;
        for(var rank:int=1;rank<=25;rank++){
            if(remaining<int(VIRTUAL_COUNTS[rank-1]))return rank;
            remaining-=int(VIRTUAL_COUNTS[rank-1]);
        }
        return 0;
    }
    // Existing v2 serialized row shape stays unchanged. Untouched virtual
    // profiles are generated on demand; only settled matches write a row.
    private static function lookup(s:Object,dm:Object,key:String):Object {
        if(!key)return null;
        if(s.rivals.rows.hasOwnProperty(key))return s.rivals.rows[key];
        var seed:int=virtualSeed(key);
        return seed>=FIRST_VIRTUAL?virtualRow(dm,seed,virtualRank(seed)):null;
    }
    // Fictional, stable aliases indexed by canonical seed. This is a label projection
    // only: existing v1/v2 keys, rank/streak/profile rows and replay/history bytes
    // are intentionally untouched. The compact catalogue is unique case-insensitively
    // and excludes old canonical key forms. Do not regenerate or reorder rows.
    private static const DISPLAY_NICKS:Array=(
        "marshmallow|RikoAnt|xalir.zeno|Pereli|xLeo26|kiki-me|MidnightOcean|ink.mila|vxmarali2|lime10|pixel.toast|seranaka21|seroxoz|asa-ox|Soupdriver|puleon.ilya|Panda78|sleepless|Kai92|heyPiston|hinanaesh|murinoloeo|cosmic.tiger|south.lark|lamepilotlol|thunder78|zfelan2|Tarair|AshInk|turion.nico|oseleontu2|mio42|dureloceeon|Cloud52|sparkplug85|dune_anya|lazyowl|esko_squid|shard.ena|brightrunner|Pepper27|springorbit|ModestLark|lucio_ramen|xKoda63|west.pepper|solarpoet|goldenriver|YukiMira|hotcocoa|xalimre_onion|moth43|noammo|okfine_7|comet23|red.baker|berion15|WindyLake|rianchalk|zeno_shard|Norado|hushnow|cosmic_rider|Zaruanvoola|vikosax|lilacfox_19|frozenflame|anya.niko|saltyghost|zokadoona|Gentlecomet|mirerion|Kinelo|coal25|coffee49|windy.badger|Berry68|imVlad0|south.otter|Zokesh|zeno07|zeka|NinaZen|tiny_lynx|Toki10|rainyvalley|ZenoSean|Remi74|lani07|xNoa4|Soupday|hammer.roma|ModestRidge|MidnightCrow|zaki22|hungrypepper|littleArno1|kalidovo|Maro56|highland_bolt"+
        "|Slowant|emberemb|longweek|frozen.rover|midnight_rotor|rustbucketz|miledo.lior|hungrywolf|rineir|JoriTaki|Zuri54|tarenvo|zane17|TaloStone|genin|west_creek|breadsticktv|raccoon.kian|zeromaker|steel_gyro|xseneo2|nokirain|Tesarokoula|itsHill|shark31|pulesmo_rice|monuth_motor|ElinOrbit|miru|lazy_fern|Dust82|otesal2|ash_ember|timid_wrench|elin-me|Raccoon51|ramenbowl|bitofluck|Midnightfinch|winter.toast|hotcocoax|oneRunner|mango_lani|saltysailor|ceril|viril_rover|black.panda|max.ena|StaticAlloy|vxtarix2|ArnoThorn|kenoli.ilya|wickedradio|Tineno|riverriv|tenuz|zarezto|Chai12|lio-z|hiddensnail|smith_pasha|seleyrgeodo|burntgecko|theLeaf|elivalley|Belothas|nico_piston|snailmail|henazra10|MidnightEcho|halfawake96|Wildtaco|nori_29|zero_shark|ronim|paperclipgg|papermochi|snowmoth|SolarRover|mossmilk81|keno_12|xVera42|Dusktoast|burntmoth|mirirofe49|ena.lior|dorak|aki777|Yak70|justPasha3|LinaGear|softserve_3|TokiKani|whiteradio|bravepulse|ranili_dune|Tesix|salia_moon|wild_echo|rice35"+
        "|sanion_koi|steelmoose|maker16|kirinore|NeonCook|bluehour|modestraccoon|tolexan|naruansi|EmiMotor|Vikeyaes|Nofuel|kit2008|tekayr67|RenRune|blackwheel|sandwitch10|kiki_86|kalece|bright.ember|pistonpis|varuli61|DanCole|AnyaBee|Pulesh|veninoeir|winter.tuna|Sora69|autumnrider|NaluNico|Serili|LukiZeno|storm.cat|moraxpe|tinfoil|realVega8|vorayrace|skyhook91|tori07|xLior18|bugjuice|ciroyak|durona67|zokion10|solar.planet|Mochi80|RenHeron|velvetriver|vico_nova|coldtoast12|brokenknight|misty_rain|kinish_radio|slowmotor|teaandtoast|blackgear|xKeno16|RisingDrift|joloribe_maker|ashcat|talian|bluegecko|kolas|Velena|moreyrash|blacktea|tim-ok|hiro07|teaandtoastz|stone_ben|hushnowlol|westplanet|soupdayv2|teo1997|brave.owl|pixel.drift|cereoma_hill|bearbea|tired_echo|sulili|toastybean|hidden.moss|rising_poet|yoririvet|DarkBrew|oereonuno|Vlad97|rami-z|nerio|zekesna|Hiddensquid|sleepy.radio|oddduck95|solarghost|Nalanna|wildfox|mochirollv2|Saltyspring|coal67|cleverpeach"+
        "|davi_52|bitter.ghost|siliah|hiddensmith|senith.hiro|oolong70|misty_rivet|toaster_4|CodyCedar|henerso_owl|tesoceiah|yayo_89|ganus_yak|valeo_coal|itsfine_18|old_tiger|midnighttea|emi.max|Randomecho|Toreliela|Murila|risingpanda|Salarado|ironfrost|tenaszair|vico.elio|whitetiger|risingkoi|onemore|rainyday|spring_coffee|zeroridge|oneEsko5|snailmail_17|Spookyplanet|tenino|keniyake70|spark_kai|flatbattery_11|KikiYura|lunar_leaf|wrench_dean|zikili|rivet_anya|Hiddenbeetle|imKeno6|joluli|Tiredstar|vxzokuxpe2|violet.pulse|taker|hungry_fern|mrHill|bitofluck_15|Rainyrider|xFinn41|littleLani1|hollowrover|zerotin|genice|taku_yak|solelide|misty_noodle|timid.valve|Ashpoet|felix_mochi|Vokor|vico.vlad|Valux|Cloudyecho|bubblegum|Muroceeya|Naruli|clever_scout|Stormgamer|miraceveaz|Lowkeybaker|dark.flame|LunarFlame|Zekiah|porozne_ocean|belodo.yori|NikoJay|yayocomet|TakiLino|Angryrune|darkhunter|yuki.kimi|pixel.flame|bread.ilya|Mistycrow|thorn90|kumi_cricket|Oldtimer|crayon63|mischa99|windymoose|TimVega|Poredoim|imLeo0"+
        "|bright_squid|pulse_rami|darksmoke|west.miso|skyhook|early_pilot|luckybadger|odd.wheel|yuki_41|tiniya39|Belesh|delesh_noodle|FelixRover|ash.rover|Gonax|Urbanthunder|sananbiena|golden.pilot|YoriHiro|realTaco|velvet_maple|tomibaker|sleepy.bolt|Ganesh|yardbird_4|EnzoVico|xZane10|mileladu.max|luca13|springplanet|rustbucket_4|LiorRen|tesuzla|pepper_kai|wheelwhe|milus_bolt|kani_92|jalia|angrypiston|rainybrew|Pulirose|ElinLeno|cirosnail|toreria|NoriHeron|Shark8|Selikaro|toastybean_20|Retroowl|Vikona|pudding24|takimve_radio|windy_ridge|tosadoeya|justSesame|winter.cat|sleepy_plum|AnyaJavi|storm.rotor|NeonRover|lucio.fedor|midnightgyro|fedor_hammer|itsBread|fox.jax|lina_47|TomiYura|ghostnote|paroth|wickedbrew|javi_71|Whitesailor|KioCrow|talashia|riniz.finn|Moriya|tomas_thorn|dalim.cole|neontuna|luckysquid|keleon.noki|Spookycoal|kiki_rivet|henuthba52|fishstick|felix.esko|notMoss|jolez96|AngryClock|noidea|southcrow|nico.pasha|hidden_carrot|Lazyduck|Ryo58|coffeefox_13|mochirollz|iibireli2|flipflop_10|starfruit20"+
        "|koleonion|north.dust|milayrvi91|anyavalve|koda_cloud|Lunarspring|zokes|suloli_squid|takesh_squid|luckydust|goldenink|asa_80|goldentiger|teaandtoastlol|mira-ok|kolizmiila|Yuki87|cook_cody|popcorn|mokapot88|spooky_knight|wildthorn|xalelate|mio22|Reles|mellowocean|seanonion|cat51|bakerbak|zekedo.esko|SilentTaco|squid_tomas|RamiRamen|Moniro|itsfine79|tori-go|sleepybeetle|RuiDuck|Goldengear|seninto_yak|salty.hammer|AriPanda|zeroshlo59|Kirel|angry_wolf|Clock74|sleepy.noodle|wickedgecko|ledal91|Venakbe|xVico6|Moneonseel|softserve|toki_rider|meroz_panda|cedar.jori|enzostar|mila_wire|zeruz|sasha.vera|mila1997|renir.zane|UrbanClock|esko2008|plasticwrench|Kani15|busstop_10|emi_96|kir2008|eren.lucio|tinin|gyro.aki|tiger.felix|voriya18|lostbee|mererve_smoke|dune.ben|Ranayr|oldgyro|zladiksa2|justone28|vxvokece2|spring.radio|itsNalu4|Feriliion|Raccoon50|saluthba|smoke.zaki|soft_rain|gearsoup|zenur|gonekimi|Cleverramen|motor70|pixel.creek|heyWrench|minaleaf|shy.squid|LinaRia|doruan"+
        "|noop_13|mossmilk|mariahta|imPlum|Shyrunner|Teseziya|squid18|frost11|Monuli|haneya60|senin|kay.kimi|shy.rune|Brightwire|RustyOcean|deepwolf|lunarrain|milecero93|oneWire|biriro_miso|fynn_52|storm_duck|lio777|Zereluz|talo.lani|Thorn96|TiredMotor|theFrost|vxtorin2|dorali|hollow_cloud|bluepanda|zenalimi_orbit|notVlad4|heyHiro5|frozendust|birox|red_poet|okfine|Miluro|angry_onion|moriroce|saltybrew|hollowrunner|vikiro_rider|Aki96|hazy.sparrow|papercat_20|Jalaliona|ghostfox|dusk_wrench|justJavi9|valas_cloud|halfstep32|Sinado|Ranasbaiz|tomi01|lazyduck_12|xLevi94|seruro|elin.rui|noki1997|calmer_thorn|gecko61|pepper_tori|RedPeach|lark_tani|lazy_toast|Tenikkaedo|oddduck|Noki54|xNori30|Nova48|MaroValley|CalmerGear|zane2005|littleRia9|itsGecko|Wickedrotor|PaperAlloy|keluli_brew|hotcocoa_12|RedMonk|Dureonu|takerieno|eren2008|mikocomet|noPilot|breadstick|Loro|Vekianeyr|PlasticCarrot|Hinartoelo|oldschool|lino777|Jolalijuece|ari_nova|dusk.tuna|leduan|felair"+
        "|iiranak2|Duck4|monaoli|xkaraxvo2|Nalodoaz|SaltyKoi|nova.hiro|north_clock|sulozpa|Minocevi|takil.lane|keneshsauno|ren.jori|BrokenGear|clever_cedar|zeroberry|Goldencloud|westbadger|midnight.valve|sleepless43|Lane97|oerethti34|wintercook|modestcomet|lodumsa_gyro|renaxa|toaster63|Greenleaf|yuma-z|lunar.maple|zeno.ria|Nereoaro|ArnoCloud|violet.valley|Morion|cloudybread|solono|cody-z|sinothseum|dori|burnt.maple|Velvetberry|baruligo_leaf|tinaritaila|slowridge|berry31|lilacfox|emi.jori|toloriedo|duskclock|vireirsa32|rustytoast68|lorece|softmaple|tomas.mila|zeroember|Oddcarrot|hushnow_19|lynx.joel|rune_lio|Dan36|renena_lake|mischa.asa|Fynn92|moth.roka|squidsqu|StaticBadger|parola|gentlechalk|kelumyo91|teo_8|duskalloy|theBeetle|CodyRamen|Risingdust|Springrotor|Jaloz|Lucio88|cliffsidex|carpetpilottv|mirabeetle|remisnail|mila777|wildnoodle|mosshead|kinedo_echo|hanuth51|shard.juno|brave_miso|sleepygecko77|duskplanet|cole_53|kiki42|finch53|autumnleaf|littleCricket|dimaraccoon|EnaLuki|steel.beetle|Ranimsiuli"+
        "|vorali|xKai65|Kelui|west.thunder|kir.kio|paperghost|dorin_bear|xYuma43|RianCiro|greenriver|batterybadx|Hineonna|xalio_gyro|toki_2|kariairo|creek49|zekenate|dawnpanda|MioKoi|Coffee14|SpookyScout|cat24|taku2008|rainy_ridge|olorurvo2|moran31|hunter75|Brokennoodle|Stormcreek|soleyr_ember|Coffeefox|silver.bolt|Ironhammer|SteelBee|seri|lucio.maro|zenoth63|xanen|Zekace|catnap|oldboots_2|TomasEmber|koi88|tim.koda|calmer_ghost|merice.ben|bareyr|turur40|koleri|berul_ink|Sandwitch|Zokaxeir|TimAki|merize|Delil|TimidRune|yardbird34|Feranapei|VeraScout|talo_56|lemontea|ceru.pasha|lorur.jax|halfawakeok|pixelcloud|sasha_hammer|PaleMotor|Softghost|ramen23|onemore59|Juleshari|esko-me|rinoyak|littleMochi|Dorela|Sesame83|mischa.ivan|cliffside_16|tani_75|Tinushkaodo|west_raven|TomasRian|hinuli_gear|KaniWasp|midnightteax|Xaluno|WickedFinch|spooky.moon|Fox49|cloudydrift|relil_piston|fishcake|weekender|silver.mango|tinozfe|gamer49|bereoxa64|ShyYak|Moneloke|zokush"+
        "|Littleduck|rootbeer|miluth64|Vokur|turak_duck|JaviInk|cosmic_cat|CleverMaple|dontblink89|justone|Taco43|Ink30|sean04|Birian|straycat|vegabeetle|noThorn|copperpilot|esko_drift|driftwood|lazy.dune|halfawake|nobrakes21|ganuanxaath|plastic.carrot|tinenvi91|ladido_berry|talusax|highland_radio|Kirush|nararuro|midnighthammer|cerola_raven|NinaCloud|ZakiYuki|DanEsko|earlyfinch|iiviruro2|keno-on|kelonoja.noki|midnighthunter|RuiNina|FrozenCoffee|jolosh_rider|rinostone|ari.anya|plastic.dust|deliroga10|pulion|angryink|cloudyink|delelasi48|rustbucketlol|DistantFinch|yorono|rusty_comet|golden_valve|luma.luma|badwifi|wire.cole|pingless74|imHammer|SilverTin|minairre|cirogamer|sulumno_spring|xanem|nobrakes|Esko22|dalotho|javicloud|shymoose|braverider|selon_moss|staticecho|salari_smoke|nohelmet_19|rhea_29|Brokenwheel|kelinote.vega|vikas69|sasha.pasha|Naraxmian|theYano8|DeepRidge|Frozenthunder|Teafox|oldboots35|ciromoon|smoke.keno|frozen_carrot|vicosailor|Spring49|gentle.owl|lodenla.elio|Torion|oereobe_rider|VelvetSparrow|Delessa|autumnsquid"+
        "|Vokeru|xKeno53|cereoce.levi|redbean77|veno.arno|Ranimziedo|skyhook56|lowkeyocean|Calmershark|suga|lark91|lunar.runner|lowkeyknight|duck38|levi-on|noodle_ria|wicked_moon|lowbattery|osanilxa2|fallencookie|teo22|renola_shark|thunder_levi|SaltyPanda|xAri5|samhill|puffball_18|kiremte_rotor|Cerece|random.frost|Minazen|north.hill|valleyval|rainyfoxlol|storm.squid|naptime|dusk.heron|kelola13|RuiThorn|snailmail_2|minari_brew|moon.boro|realNoodle|neon.wasp|frostbytejr|tired.otter|Solargamer|pudding|darkbadger|salty.rain|straycat7|rainyfox|ghostbird|Minadokeik|YuraKoda|pixel.valley|Spookyraccoon|midnightscout|Zaki87|hare_veno|green.hunter|deep.thunder|zoketh|vera.ivan|westnoodle|cosmic.piston|TakuLake|hinino_ramen|Silis|LostThorn|vokar|yano_32|korionse|yak.tim|iidalaz2|xTomi67|noa_50|RuiJavi|Saltysoda|murili|kelem_pilot|paperboi|southridge|EliKoi|Rustyecho|zikezleu|nalu_bolt|fishcakejr|Ghosthunter|Pareriro|luca-ok|snowmothv2|gentlegamer|wildmonk|midnight.smith|Toki18|ari_74|grumpycat|winter_river|soreya"+
        "|hollowcreek|Lorurga|Timidcarrot|realGamer|Darkberry|radio_davi|Yoraya|Leo44|radio_juno|Neonmoth|MellowHare|tuna.rami|oldmap|finn_onion|Javi77|VicoYura|toastybean_9|ramitin|winter.pulse|notRoka0|Rian61|silent_frog|neon_fern|max.lucio|xCole27|tired_knight|Karulaen|quietcedar|Vico19|zikaro67|LumaCedar|Rustychalk|lazyduck_17|dalush58|keno-go|coffee.juno|moth.zoya|soupdriverjr|neon_baker|JoelRui|Nori96|sora22|vali|xYuma48|Mireth|clever.moth|toaster|xEsko40|vxsalon2|oberixve2|cheesepuff86|heyLeno0|theStar|hunter_riko|morurash|oolonglol|dustbunny|tesono|Mokapot|Juleloodo|zarur|notmyturnv2|senusaz|gecko89|keliah_ant|Lediniz|morece.javi|MinaRidge|kenoli_cook|Birothke|FedorOnion|steel.piston|Birario|theEna0|imJay9|Zereliari|senoli|parel|Darkcat|darkstar|pixel.wrench|lime.lucio|vxsanoli2|brave.clock|Puffball|batterybad|thunder_taku|pale.valve|Coal55|feleyr.kio|tinyhands97|seliahur|thriftmech|mrLake|ilya-jr|milkshake91|hiro_19|Teseosiuno|Mischa93|mavi17"+
        "|Solarsesame|Remi94|CiroLeno|Badger93|Steelbrew|heronher|Hiddenbee|SteelAlloy|xaniya.felix|teaandtoastx|sparebolt|Rainymaple|hollowdune|Nohelmet|loracejueya|mischa.riko|BoroCook|Bee89|deeppoet|soda_taki|imOrbit|pandapan|Pingless|lamepilot|ari2005|tiredwolf|xalidosu|frostbyte|realAsa7|sparrow_ena|Ronul|fedor_69|Bireyrith|colewasp|takiplum|PixelBear|Bravesoda|tolezona|Torado|lior_sesame|Loreya|noa-on|toriocean|Rustyspoon|maple.remi|Cosmiccreek|mochi_mila|coal72|teaandtoast_19|nalakita_knight|BitterNova|wolf71|lumamochi|mio.anya|dust.luki|mireobi|CalmerDrift|wild.owl|cloudninelol|Felix79|dima17|hiNori3|pale_cloud|loraki|Teseirum|delori_finch|silver_miner|KodaValley|iivireno2|Miloliul|burntrover|old_spring|Copperbrew|xMax83|ria_ocean|Jay39|Lake28|lost_gecko|sasha_onion|vorin_monk|Ashrune|valley18|Kelaya|PaleCloud|luki01|loriz81|ilya2008|Distantcarrot|snowshoev2|earlyorbit|Genoal|yak60|Fallenfinch|KenoRino|gonesve|ironink|coldtoast38|Noriredo|noki_97|oneMango"+
        "|ramenbowl_15|noFlame|tuna.luki|Loral|mossmilk94|BitterSquid|old.wheel|tomas07|realCoal|noro32|zarurou|Crayon|kirona|lemontea_6|calmersnail|birilage_yak|ganande|ranoli|monice85|Onion15|brave.hunter|Joel4|veneri|WindyWrench|planet_jay|midnight.wheel|cosmicember|LazyCedar|Fynn40|KosaCiro|sailor.ivan|redlark|snowshoe|Ronulada|tani07|SamYak|Emi24|wild.bee|Parashsui|Raccoon47|vokena67|slowpoketv|northnoodle|benpepper|cosmiccookie|ZakiRidge|ZeroSnail|mellowcarrot|EnzoCoffee|clock87|blackthunder|littleRadio|SilverSquid|nightshiftgg|Ledeyaori|mina_24|varuspo_pilot|Angrybaker|kanispark|viruredo|carpetpilot|sparetime|velum|Brokencreek|coal69|dontpanic|planet.yayo|mirush.kai|yorimono|oddduck_20|tekex_plum|LostHill|Torux|pulse.eren|dustygecko|Mellowcookie|Senekuan|dontblink|knight_kumi|oldboots|KitYuki|cheesepuff|ganurofeair|storm_ant|cosmic.owl|MaxBen|roadkillok|relayr|maple_roma|Ridge61|drValve|ivan22|carpetpilot5|bright.planet|duck_ryo|bluerover|Ilya66|Lowkeystone|Mochiroll|vxlodarpa2"+
        "|jax1997|ranathela|aki-ox|yuma_36|echo_cody|hollowbread|yayo-me|yayo_7|Vega15|monona_ant|RenInk|snowshoe_20|obelido2|milali54|minice_cat|flame_rui|CopperMoon|luma_lime|zanebrew|midnight_moth|mellow.runner|moreireir|RustyPanda|Wickedgamer|Lark83|dalos|YanoFrost|paruskaes|fereoxa57|inkblotx|sparkplug|zoricesa|RiaBeetle|zikiahelo|taku-ox|cat.mina|tesodoza|nalu_42|sanel.yuki|leaf.cole|whyme|lorelaash|Gearless|cloudytuna|WhiteRice|frozengyro|joel2005|yoribee|pilot.remi|LittleRaven|Kalulapaiya|Durazmi|IvanYuki|autumnvalve|deepthunder|catcat|zeneo|SpringMochi|Braveocean|Heron92|palevalve|milal|yura_21|wicked.ink|ridge.eren|Vokekse|senunoem|ren-go|burntmoss|xJax46|niko13|tiny_pulse|foghorn|rinodo|hammer.lane|miso_vlad|Brightrain|mango97|riko_wolf|yuki.juno|Suluzko|wild.baker|vera-me|plastic_gear|lazygyro|mrLark|sean_44|xdelex2|LunarCoal|muris|bear_remi|tenu|sinino_mochi|koleliali|kelathpuiro|lucky_stone|DeepSpring|Dawnsquid|sleepycoffee|berirore"+
        "|WindyOrbit|tin_roma|LaneChai|iisolul2|zero.wasp|solar.rotor|virimayr|vico_30|lino-go|xIvan69|salianmour|justYayo2|ant.javi|GoldenSailor|itsYayo0|rian01|harehar|kiruno31|lina.jax|Anya43|kenemke15|whymejr|ZeroSoda|ironhare|coldtoast|leaflea|distant_moth|tolulaze|xRia85|mochiroll48|morino_dune|asa_8|Toraya|LowkeyMaple|hollowvalley|teaTime|flame_vlad|mikospring|littleGhost|MellowTuna|cold_planet|ZuriElio|inkblot_12|justVeno1|inkblot_14|RetroRune|FrostyNova|spooky.crow|cloudyorbit|lior.elin|rinimice|Ghostraven|red_tiger|renminer|poralixa_maker|tomas.kimi|spring_clock|xYura3|slowtrain|noreonvi21|RandomNova|feleon_lark|solodoeki|oneKiki4|nerer.nalu|silent.hill|old_lynx|moranaha|skyhookok|Barerath|pixel.sailor|SlowBear|vores.vera|smoke71|noa.roma|burnt.gecko|zenesh|cold_thorn|murosh_nova|mellow.bread|LazyRain|ben_hunter|javi_sparrow|salty.smith|serir19|Raneloke|nottoday|daydreamx|zerowasp|silent_toast|enzo.maro|papertin|Xaniroace|sorasmoke|Serotheth|milamochi|javi04|lunarpilot|wrench_leo|lucio-jr"+
        "|arno-go|xVico62|sini|TimMio|Hinekiado|zikiono|xanono|dalori|skyhook36|LinaMonk|taki_tuna|LowkeyOwl|VicoWire|solas_ember|zokaya|Lazyplum|YukiFlame|chalkcha|kimi01|AngryFlame|yardbird|ilya_carrot|HazyGhost|mio_76|sleepymonk|whitebolt|selicevaodo|cerulza_clock|keninoili|zerobee|sora-ok|tim_raven|Oddnoodle|FynnRover|moondust|souththunder|puffball82|white.runner|Lorinoloos|busstop|Kinayaos|roma.riko|davitoast|lamepilotz|ramen.cole|pasha_89|Milkshake|Karakaro|Dururopui|genolito|wicked_rider|miriline42|Cerinoviece|mossmilk_17|mio-go|Windymiso|Salusso|teafoxv2|rusty_ridge|xNori16|slow.dune|notDrift|duck_miko|seransoice|talo04|Toral|FelixYayo|gonozba.fedor|mores52|timid.gamer|oneYuki4|pareloaki|tarula|burntspring|odd_hunter|Lucio19|cobaltmoonjr|koi99|Ria48|viravi|theFern|milkshake_19|xMiko95|vera_77|distantant|Beetle17|HazyPepper|solarowl|hiShark|kolon.boro|oldcoal|TakuSean|cleverfern|berish62|ledenoeki|flatbattery|Hazycoal|baril82|gentle_spark|Maple70"+
        "|bee_juno|ashbadger|kiki.ari|noki-jr|LittleLynx|NoaBread|Wickedkoi|vikaceino|rustytoast_17|relonpo|mochi78|SashaMaker|Mistybread|reneir38|baker68|theZen7|silverstone|springsesame|scout_ena|Turiyaash|Oerozre|sean-jr|timidthorn|seleki_rover|grumpycattv|Tekizeir|sanian|MellowAlloy|teaandtoastv2|dawn_spark|gyrogyr|Biriroeir|riko_badger|danridge|GentleThunder|dune73|risingsmith|south_cloud|BenYuki|creek_dale|luca_ridge|HiroRemi|renana|emi-on|rinix.ryo|raccoon52|Cat26|hollowhammer|Henisheno|ronexeli|drift.tim|zaki-ok|berusa|codygear|halfstep|midnightghost|kenix_cricket|xHiro87|dune96|vikor|frostbyte_1|sales|teaandtoastgg|yuma_33|lanesmoke|delekiva|Mereon|arno_67|redchai|sora04|LucaPanda|frosty.monk|xElio72|hushnowjr|rune_keno|ramenram|sereriaya|Tin18|justMina3|pixel_badger|bonkbonk|wild_squid|Poresena|lynx28|xaneno|maple78|greenrivet|mirodo_pulse|sasha_67|seloceza64|Porariish|scout66|xDima26|zserath2|tinim_dune|slowradio|beetle.vico|blackdrift|DustyStar|zekeyazo_valley"+
        "|breadstick_19|Luki48|poet.lio|zero.panda|noki-gg|heyScout|mooncake60|kelan.kai|yardbird9|geckogec|rainyfoxv2|urbancook|YukiMaple|knightkni|goneshme|Valanakiido|zekuth_rivet|Kelula|turuli|dusty_spark|kay-ok|moronili|Redthunder|lina.tori|Solarsquid|davi.nalu|kinali|tinfoiljr|senio83|rising_lark|selek|early_bee|LiorBerry|LostDuck|urban.gamer|solar_thorn|Merirloayr|velvetcrow|vikuxi|perali|KitMio|kosathorn|sleepy.mango|vxoerakika2|morosh_berry|hungry_runner|bear_kosa|longweek_2|kiro20|lowkey.spring|kinul|rononamu60|gamer53|Silverthorn|pilot_zeno|Jalakve|iikirus2|redwrench|yura-ok|DarkRune|steelmoss|NinaDale|tinyhands|haneoedo|spooky_moss|Neonpoet|Dune24|zorovo|hiddenwolf|noammotv|lazycoal|Pasha36|TeoCloud|Lorumeon|Yak55|SilverToast|valve_toki|noki-z|soupdrivergg|urban_badger|grumpycat_15|moonmoo|enzo_17|nightowl|Moneonus|BrightEmber|cobaltmoon|Dustybread|heron.ren|cliffside|maro_13|zeno-ok|niko-z|crow38|yardbird_2|drNiko0|bitter.wire|zen1997|ranath93|Brightvalve"+
        "|teaTimex|tosinolooth|early_spark|mellow_bolt|venionvi_tin|timidmoose|yanoramen|puliau|tinfoil_17|UrbanMochi|luki-go|Tomas23|dawn_cat|Julesh|zerion88|noawrench|velvetmonk|Bear74|rustykey|beleirte|River72|noodlebox|teaTime52|xLeno46|Ronalitu|riner90|seriahmo_tin|genunoim|Senioori|Vireyasei|plum_jax|wasp_enzo|rina|staticpoet|lorilake|lorairoeian|red.owl|SoftSmoke|dalebear|shard87|Dima20|northridge|Calmerchalk|xMina40|distant.hunter|gentleclock|Salath|noacrow|veno22|Tinycookie|barariith|ledelo_bolt|kumi_37|henino|justNina3|TinySquid|zvokex2|xLuki58|tekuzsi58|Merezula|Zerez|ria1997|itsToki2|tosino|emi13|kani-ok|Relis|white_gecko|Vikarsaiz|velvetpepper|quiet_lime|smoke.lani|justKoda9|lazyduck3|xYuki89|violet_maple|mila-on|coal94|naptimegg|morishkouth|lorenovi|Mina20|talem76|Mellowbaker|Ladenna|pixel_shard|Stone17|korulse|oerim59|Ramen95|hollowocean|hini|hazymoth|pixelmoth|luma_29|ArnoTori|gonio_hill|burntink|wicked_peach|rootbeer_8"+
        "|spring.poet|moth.kio|pulair|xRoma81|dale_ink|zenuli|lorilave92|dawn.toast|xDale26|iikenar2|Ren68|Lodothloil|irongecko|HiroSquid|gamer61|kumi-z|ranelioz|narari.boro|Ink84|realLeno2|midnighttea90|DeepGhost|puffball46|autumnradio|Tekixali|eliocrow|RisingMoss|HiddenBadger|koi86|windy.rover|bugjuicelol|tekizvi|notValley|Chalk63|hiElio0|fynn_83|zeriya_tin|Sora83|keluo|gearless87|Zane9|renado20|alloy.mavi|flipflop|RandomNoodle|Tenili|morari76|Ren78|mellow_shark|early_moth|poreir|ashcreek|little_ember|Solodo|hushnow92|felix_47|merath|Coldthorn|NoriBen|yorori|zekir.zaki|DistantBerry|ladola74|xVeno47|relush.keno|papercat|zenoneo|lane42|Midnightlime|Zerolime|foghorn82|arno_maple|mores39|ramen_elio|AkiRune|LuckyOrbit|Staticstone|Runner30|theIvan3|heron_rhea|Felelze|taloz_rain|drAlloy|mrCookie|takathado|Rui77|plastic_squid|enzo_crow|genecesa|yoruxmo_creek|pepper.pasha|vera_fern|Keniri|toreshir|Echo81|varakko76|riathunder|tesayr_drift|hollow.koi|Duraceona"+
        "|KaiKoi|wildmint|doroth_piston|oolong|yuki-jr|Scout87|oeradoja|DawnRaven|delodoir|sleeplessx|littleGear|minoox|brave_planet|highlandbaker|VegaToki|pariya44|venoriver|soroshith|MistyAlloy|kalal38|brightspark|Gonolaosh|zikuanino|shy_motor|veniroia|Paperclip|miso32|okfine_17|urbannova|Shark47|cheapticket_1|yuki-ox|TimidBrew|Talakiz|Windygamer|Timidowl|itsCloud|loraska|foghornz|takak|Ronizsu|kiros|whitepilot|hineonmi66|vekeovo73|Sorulapaelo|zeroclock|xDean82|Morilauno|luckymoth|itsFern|fallenbaker|LioAnt|yuki_lark|kikicarrot|leaf.joel|rustbucket|minen|kian_valve|Lodizvi|Beleriux|Sulaligeili|VicoHill|west.smoke|NoaTin|Hazymaple|breadstick17|frostypiston|Sesame39|vikunore|lunarcook|lamepilot_5|zikari_hunter|leaf69|FrostyBolt|max.kai|silver.wasp|littlemoth|earlypeach|autumnspring|juno.riko|anya_41|tinyrobot|spring_ant|lowkeysmith|wild_dust|loroyo|frozenberry|yano_pilot|copper_ant|ramen.maro|anya2008|rising.spring|peppercorn|random.owl|kireki_frost|lucio_50|roadkill95|south.ghost|lostagain"+
        "|vladwolf|bravesquid|kinariana|hollowraccoon|xFinn44|rainyfox71|vikux_shard|Xalax|vega.felix|duck_zen|xanoce71|xTani36|angry.wrench|kai.keno|GentleRider|peruropu_miner|mina_planet|tekor|SoraThunder|Voroian|spring.mischa|FinnFedor|Oeroxor|asa-z|kumi.luma|hiAri3|palefinch|vokonare53|keneirmo_rider|siluxxa|zenar|xalairteola|hollowsquid|dawn_mochi|hazyknight|Koda82|xKai73|ghostbolt|Ryo23|ShyBread|minari|kololaviace|takaceto54|northplanet|rhea.pasha|LowkeyGear|tani_5|jori.talo|xanax49|oerolimi53|iineruz2|rineki43|nalu_star|rusty_dust|north_berry|Neonfern|max_53|distant_coal|coledune|Kirasheri|Rinem|peach.ben|spark.rino|noammo21|Arno83|nereo|kai_58|parice|xTani12|zokeyrfe24|LaneRoma|bubblegum33|distant_maple|QuietBeetle|Velvetowl|silekiu|goldengecko|ronelze.nori|noKeno2|Hazypeach|nameless_8|ivan_53|QuietInk|kay1997|maplemap|Distanttaco|felixhunter|imMina0|Polarbear|dean.miko|nightshift|lane-on|xYura93|lazyduck_10|Miliafe|silentfrog|popcorngg|bugjuicev2|berado|kian13"+
        "|springchalk|deeprover|neroth|fynnsquid|henik|Feralikoos|Thorn66|Vekecemoes|Soda95|moracetu24|xNoa49|levi_56|dima07|toluxuan|Mio66|lucio.ren|Vikerime|northbeetle|highlandplanet|hungrypulse|zzoron2|taku.rian|toastybeangg|DarkMaple|jamjar_20|velono|Pasha60|Saliomi|Spookyknight|sora.sam|teaTimegg|frozen.tin|dimaridge|Oddlark|leno777|Elin86|akikoi|mellow_lynx|vorathteer|vega_66|darkthorn|AshTuna|felix.vlad|poet_yuki|esko2005|smokesmo|yuki17|TinyMango|AsaTaco|xZen90|vikox_badger|Cleverwrench|Karimge|angryfrost|koleth_ember|chalk.leo|berorime_thorn|theLino5|lenosnail|znoru2|bares.noa|blackbaker|narereya|rusty.valve|Suliah|tural31|Maple8|Burntlake|dustbunny_10|Wickedshard|Xali|ramimoth|vico-jr|bread26|veno_mochi|gonarire|midnighttea21|Reneiraya|Taku42|daydream|keno-z|west.bolt|vokidoox|HollowClock|VicoLuca|zikilaki79|OldPilot|Wildsparrow|KumiVera|kosa_stone|Calmercloud|notmyturn|stonesto|Salula|rustytoast62|selosh_carrot|Vlad56|noa.rami|dan_94|autumn.runner"+
        "|Velvetpanda|Redbean|rotor.nalu|urban_gamer|springberry|marex45|zenoshard|heron.ilya|GhostComet|ria.ari|StaticMaple|Nerimus|moreno_moth|venirouth|inkblot|mochi_luma|noidea68|levi.fynn|esko17|spookyramen|skyhook73|NorthMango|Clevercricket|scoutsco|FynnLake|carrot_yori|Cloudnine|softserve56|senari_wire|urban_duck|Zikiaheon|Zenus|bittersoda|Haneonari|velvetbrew|Yori28|rune_anya|silver_tin|heneon_creek|talo_23|Sinemkoosh|windygecko|ant_lina|Darkfrost|fallenheron|snail_joel|Soricega|naluradio|sailor26|teo_79|slowriver|HungryOrbit|gentleant|merushoe|Cloudycomet|Kelanabe|ghost_shark|imGamer|Tolona|kirim|enzo.zen|golden.lynx|renekse|flame_nalu|KaiGecko|emi42|ink_jay|norishvi.noki|kelesh|seruliyo_badger|HollowPlum|violetspark|iibelido2|Zekuleo|imKai2|kiraziro|blue_fern|weekender_8|greenmaple|Feruli|ash_smoke|smithsmi|Timidbear|minoxes|vikem|hiniah.riko|solar.leaf|xFedor47|talo.jay|lazy.rune|kolali_plum|seloshka.nalu|bitterhill|ravenrav|Tiredthorn|Hollowflame|minarunner|ironberry|duskbread|xRino53"+
        "|MilaLime|lorelai|zikoste_panda|dureli|TakuRui|monk19|static_miner|pixelghost|retrotoast|golden_panda|blacktea60|yorayr|ciro2005|kosa99|baker70|naptime75|NikoCat|javi.zuri|heyPanda|rustyspoon_6|echoech|Pasha83|paperdust|ironpepper|hill_lino|nerux_rover|wasp_noki|itsfine|ronaxta|vera_19|kimileaf|xAri53|ciro.finn|zenoli32|Toseriaya|south.tuna|Kani74|deep_mango|NokiZeno|lynx_elio|Copperdune|frostyhare|kai13|golden_chalk|Hollowcookie|imLark|voruthna|eskogamer|xTeo97|yuma_82|zen_39|sulari|itsfine_13|blue_ink|palewrench|nalu.miko|niko_69|KodaLuca|EarlyFern|zoyacreek|murux_dust|kalido.felix|merakina_moth|Tolioez|wild_moose|midnight.raccoon|senithzo|norono_bread|kaloshela|Darkyak|brightraven|kian_46|Berori|plasticorbit|talarimi|Sereois|Sinakiuli|sleepy_maple|leo_sesame|saltycedar|xAnya67|RedFrost|soroxju_fern|iipulado2|rhea2005|vorice|fallenshark|xMavi23|kimi04|oldtimer_5|noki.noa|rainydayv2|Modestcoal|Modestthunder|Rivet51|Monis|ghost.ria|GentleHammer|windy.smoke|EnzoBee"+
        "|bee.yuki|lucky_maple|shy_nova|xKai50|siluko|noria_bolt|Roadkill|gentle.wolf|siluz|whitesquid|fallenkoi|saluki|puluzkoos|vega.sora|halfawake_15|pulse_kir|mischa.kani|SteelPlum|Ranusduex|lunar.brew|viralzi|rain37|windy.maple|tenidu_toast|owlowl|blue.comet|ranu|MilaMio|FelixKir|tinim_onion|arno_plum|lino.mila|theSparrow|brave.rune|Noa23|neon.owl|WhitePulse|lodon|GhostTaco|imTomi2|golden_ghost|neonmaple|Vekok|PaperSquid|iiviranavi2|oddflame|palefox|lucio_frog|zora55|javi_15|UrbanInk|Birothex|AnyaKoi|imArno0|renionfe|hazysmoke|westriver|Tolodo|ferush.tomi|zikixteix|paperstone|nariku|paper_wrench|eli-ox|badger_ria|misomis|oldtimer_9|Kinacepeeri|tarel|ghostnote8|breadstickgg|kalisem|oldschool66|retro_rover|risinggamer|golden.spark|Solarocean|Tinoshen|Dawnclock|tinyhandsz|kelice15|iizereya2|CalmerRune|rotor31|LazyFrog|steeltiger|toaster85|WinterCricket|drWheel|frost.tomi|xZoya89|weekender53|itsRivet|FrostyCrow|noLane5|obarush2|pereirtuin|odd.bolt|oldbeetle|nottodaylol"+
        "|serice61|rinon_miner|akispark|silair|noop|waitwhat_11|toasttoa|motormot|whymetv|oneYori3|noki_18|slow.panda|Zenox|deeprider|LuckyWheel|Distantwire|bright.moose|greenthorn|greenink|puffball_19|paradoja|Tosek|Delus|kian.joel|Solimhaiz|Mileceon|oldboots_4|Zenula|nottoday77|NoaKosa|RainyCreek|rineceke|gyro.tomas|Marurozo|TimidHill|taki.davi|Hanolike|stone.zeno|frozenember|zoyatoast|NicoKumi|xAnya45|tinarju|NikoMiso|feraya17|ladiyahi|KaiTaco|varishelo|justJay5|Sinari|paperboi_16|cole_rover|xEnzo43|peraro18|pinglessz|quietowl|hollowfern|lowkey_monk|mischa_39|delan_tuna|jolith_brew|batterybadgg|rainymoose|lost.dust|early_gecko|Ganeno|BurntPlum|luca.juno|mango_ciro|AutumnFrog|zenheron|waitwhat|lucky.heron|onion.asa|Merekath|solar.owl|southember|Tolelo|cerummi_bear|coldrider|cheapticket|black_spark|Wilddust|seridose_hammer|SilverPilot|daluslo24|lino_91|moroce|ladulamo18|frosty.gyro|TiredChalk|realEnzo1|koras_bee|catnaplol|dusk_ridge|Bererix|redwolf|north.wire|toastybeanok|renush93"+
        "|winter_peach|KimiNova|wildstar|AkiSora|Julodori|urban.hunter|gyro73|Sasha9|windytiger|elin_72|Hungryclock|ink.zen|tinair|HiddenRaccoon|palerain|tani.joel|nofuelz|porar.lior|lunarraccoon|Tori83|zero.tiger|hinazbi|timduck|Windyridge|barizsu.finn|LunarCoffee|elishark|wickedrider|Xalondu|JayGamer|lost_planet|LucioCookie|Lunartuna|golden_baker|sleepless_3|blacktea53|steel_hare|kenik|mio1997|moranur|Meroli|durela|Sam61|Toralimeodo|IlyaCoffee|Rustybrew|zaki99|burnthare|Coldfox|norari|vlad01|ocean76|Zane68|angryvalley|Takuzona|kumi_wolf|blacktea87|RheaIlya|notmyturn19|iisinodomi2|ren-z|Bitterghost|zenar_carrot|noop11|yayo-ok|xaloshna43|Paperhammer|noodle37|Julor|dale_flame|Karon|VioletFinch|Flame93|copper_plum|pixelfrog|tenil_moose|jori.joel|oddbrew|sileno|CloudyCookie|ArnoBoro|suloz_echo|tinfoil_10|ToriBread|Asa34|Meriota|zoyaplum|Heron20|Dan98|Sulath|yuki2005|earlynoodle|Yoraceez|durian_pulse|gentle.rivet|angry_maple|mokapotv2|mossmantv|softcricket|hanek89"+
        "|duck56|Milon|iisinoz2|starfruit|sinesh|wildmint54|Fela|Papervalve|noabaker|carrot.ria|heyHare|poria.esko|fox11|keloceyo.keno|highland.spark|sparetimev2|Neonnova|cliffside90|iitinaro2|kelion|nameless|Squid10|tekaxke|redminer|timidhammer|justMiko0|autumnsailor|rheashark|kian_75|Pixelcoal|random_radio|bires|Raccoon70|ciro04|loresno41|cloudy_heron|zeno.zane|Rustytoast|chalk_rami|doriana43|angry.maker|Seridoas|Zenuno|tomas04|Keleshtau|modestdune|urban_tiger|keno_92|modestknight|Kit67|dune50|burnt_cat|cricketcri|pasha_11|drift91|KumiRain|ramenclub_9|viruxne_valley|Nalolaviair|heyKir1|kiki.rhea|ena_56|lunar.cricket|calmer_orbit|hiddenchai|Jalelaiah|motor_fynn|wasp.rhea|sleepy_dust|bright_radio|keliz|renixra|rui99|wicked.squid|zenil|IlyaYuma|blackrunner|vekonkeian|toronare|lakelak|otter.elin|shy.tuna|rhea_tin|tosumna_valve|Gonerfe|fedor-gg|tosozke_ghost|fern_pasha|Berry22|broken_knight|bitter.thorn|realTaku8|steel.dust|tuna.luma|sam_97|cosmic.raven|lunar.soda|Brokenclock|tolena|WindyGyro"+
        "|Yak9|silentvalve|cosmic_coffee|Lorosh|hollowrain|pareno|gearsoupz|ganor40|bright_ink|keluno|bonkbonk39|RisingGecko|frostyghost|timid.creek|burntsquid|Dalux|itsYura9|runner.kio|LucioBrew|javi-go|distantchalk|genola|Torecezeana|Morux|zenayati97|black_cat|Gentleecho|rinis33|cerono52|tesus|Duskstar|odd_owl|releth|quietspark|blackhunter|solola|mooncakez|Lostsmith|SilverRadio|ledaki_mango|copper_fox|sleepygecko84|vxtalath2|pasha_31|brightdune|brew.zeno|Jaliahan|talo.tani|Dorushnaion|north.chalk|autumnbread|lunar.spring|nori.yano|salty.rice|vares|boro_48|rustyhunter|ranianpu|cerali77|runerun|Cat57|gonana|mira99|VladTaki|feroxsi11|Juno40|lani_92|lio_29|LuckyRiver|miner_rui|tekariaz|silentrover|peraz.luma|salty.wire|kay_comet|hiro-me|mistypepper|GreenScout|CiroTaco|sam-ox|taradobe74|esko_65|nottoday17|oberidovi2|modest_lime|iitalodo2|cat28|clock.teo|Beronaur|belath|silver_ridge|Pixelant|wildlark|yura_gyro|winter_bear|silvercedar|Zikuthari|lodilaion|vxtaroce2|KenoNova"+
        "|xtekithra2|zakidune|Mirinmi|DistantRover|Lazymoose|Gonula|veliz|stormfrog|vera.roka|CalmerBear|SoftPanda|sparetimelol|raniro|neonbrew|zero_cloud|Keliro|Tekel|cold.cookie|Ironwrench|Zoranazeelo|Duskshard|Tarenaim|kian_38|Coppertaco|batterybadlol|fereshdo_lime|IvanFern|Rinedo|earlylake|ramenclubtv|xKit89|Takori|ena22|ModestLynx|midnight_spark|hazy.planet|ferurobe.javi|west_otter|lime.fedor|Owl47|KioTeo|Vokoseaz|SoftRain|noodlebox_6|ash_miso|mira.felix|remi_87|westwasp|dima.rian|fox60|Lazyonion|salino|felor|sam-ok|dorana98|oddcedar|zoya-go|iigonori2|star_tori|dalathsiodo|vxmoraxvi2|lane-z|Silvervalley|ramenclub|oldgamer|tures|catnap29|deluz|badwifi45|otenela2|ElioRice|quietmiso|xJay80|max17|Sean7|toron_radio|kaleshpaem|slowpoke|cloudythorn|mellow.knight|justBen1|noacarrot|kimigyro|Soral|solarosi|ztarona2|shardsha|toastybean_6|salty.fern|mossmilk43|silver.duck|sinazmi.nina|bolt.vera|merarko|sleepy_heron|mango41|sleeplesstv|kodachalk|zane.tani|nalianeno"+
        "|DeanWasp|xLeno22|WickedSnail|ben99|cook.yano|fern.luki|CloudyFrost|drGecko|drBerry|koda.vlad|Seledo|puffballgg|star11|cosmicrice|Midnightsquid|Lina49|ciro.keno|Mochi12|jamjar|broken_tiger|cedar.roka|cole_toast|arno2008|imEmber|zenalhi_plum|KioChalk|rainy_cat|mistypilot|Zoroxosh|Moth57|reledo31|vxbelio2|norus|seran76|littlebread|PashaMoose|nerion|RianBear|elio_84|kir1997|hollow.hammer|brightrune|sora_onion|lane1997|Zokonseis|snowmoth12|nightshift88|lior.zen|lazysesame|vekekite|Juleloax|ozarena2|rustypeach|Pilot26|jalekva|tenonlo|Yayo35|distantonion|south_peach|calmer.hunter|SilentGamer|Mirelieno|enzo99|oldwire|broken_owl|siniro|violetmango|Torinouno|Oerex|leno-go|talimza|AkiChalk|north.sesame|Kani73|misty_snail|soft.chai|virido|midnight.rivet|Mina73|seraya|crow.koda|TimidChai|morir21|KayIlya|tinux39|sean_18|steelfrog|JunoMaple|frozen_wheel|Naruliela|hazyink|Pepper37|IlyaRivet|squid.vico|koreya83|emi.luki|kosa777|Nerunoaro|solar.wire|lunarsquid"+
        "|lunar.ridge|cosmic.tuna|mossheadjr|juno04|vikion|Rainythorn|sleepygeckotv|Distantmoth|Dean70|pixelleaf|maro2008|Yori60|DanKir|cerair|zuri-me|RianRiver|vxvorilato2|felixrivet|spooky.tin|Moon3|Nalokte|silentpanda|yano_50|kumiecho|Karezith|kikiknight|ant_mio|lucky_rice|WickedMaker|xTalo30|whitealloy|mossman32|karunota70|timidwolf|oolongjr|Staticbrew|NoriDan|NorthCook|peppercorn_7|hotcocoa57|retrobrew|Shyotter|afterdark|Moriyazeur|zenush10|xNico45|lodak_gamer|Luki75|ranurena|ant_ryo|neon.onion|Selena|mrThunder|limelim|moreluno|windythunder|vararo24|oceanoce|Anya64|poetpoe|sleepystone|YanoTomi|xnarakmu2|roka_maker|Blackmaple|Hazysquid|taliyasoion|toresh|merari|Mischa86|Gyro50|KumiKimi|levi_68|Wintertiger|calmer_bread|baker.lani|peraon|Loriyaaya|autumn_smoke|takashre|zoko_gecko|theOwl|Zorothila|copperkoi|KaiZeno|theToast|paris.mira|vokece|xceruz2|kai-z|lostagain_15|blue_lake|xFedor99|hungry_ghost|kir07|brokenpeach|jori42|pixelmoth20|oneNiko3|Felix71"+
        "|Silentfinch|venedoux|Dustymoth|belia24|tim.noa|pasha_74|LinaMischa|Loreriviak|Minath|softcloud|Juladove|tolasedo|valoz_smoke|bolt19|rhea_28|duck_max|vokis24|sparetime67|mellow_gecko|soledo52|Raccoon5|misty.scout|lost.cricket|jaleth.eren|darktaco|Takeoith|ganori|teneyrke|Ranimve|nori.yura|virakite|zoraya|dawnlime|hazy.pulse|WestCook|noraz.vera|wild.ant|RetroMiso|distantlynx|moth_ria|sandwitchz|halfawake31|loreo_knight|tireddrift|vico_21|miso_dean|zsenana2|mossman|doraya|hungrybolt|taloshili|noodlebox14|Rui47|noop15|puddingx|valveval|gonaya|Lunarmiso|cedarced|mirirmeila|KaniVico|KodaGecko|Ronoli|anya_frost|softservez|ZeroGyro|paperboi44|virem97|tales|julortu_gecko|henaceela|Kian75|FrozenGhost|xaleyr|Flame53|hiPasha0|copper.beetle|rising.bread|hollowcricket|LowkeyRivet|StormPlum|remi_ghost|nori.sasha|noidea_7|mischa.mio|zeria_mango|dusty.wasp|roka17|baracemo|ZenZuri|fishcakegg|urbancloud|hollow_echo|HungryComet|Rainyghost|zhinan2|distant.bee|hinislo.kumi|solarsailor|finn.ria"+
        "|noa-gg|lio99|toloth_raven|piston_boro|TiredOtter|Violetcloud|WestKnight|kai99|mooncake35|sleepygecko_16|lucarider|spring.raven|kianecho|mereyr|xKai49|lateagain_1|nova.dima|dawn.wasp|murez|winter_mochi|SpringPanda|AriKosa|niko.ciro|ganuan|bareliiz|Paraya|kinilama71|plasticplanet|notEnzo0|TaloNico|panda16|Zekenoso|mavi_11|LunarSparrow|RedGhost|polarbear18|vxdelili2|distantsquid|Porumteiah|felanaace|timid_leaf|felexsoum|yura_85|weekenderz|Vikothse|YayoBerry|ria_cedar|oerori|bireli|tosaki96|Kiki9|spookylake|WickedBeetle|Hanari|hollow_cat|Niko98|ironcarrot|soracook|Whiteink|Serari|Henothbiar|xKosa39|barelme26|xDavi75|Zorelteeya|NokiRen|tani_squid|Lededo|Wolf81|Salizmei|windywire|hinuth|starfruit_1|hiPepper|LunarShark|Plastichunter|ria42|sanoripa|RenKoi|pululi_wasp|nori_47|periro_peach|Orbit98|xTeo5|tosenoado|ocean.lino|sora_96|xTaku64|sleepysquid|theBerry|flipflop_5|zero.sparrow|cookie.eli|cole.pasha|Tinulaoz|enacook|early.taco|weekender_10|AshTiger|justLuca3"+
        "|taku-ok|mireshhaaro|Renonouro|dawnshard|mooncake_18|felix42|RisingAnt|Lostwasp|Lorazloosh|PaleOnion|valve_kay|LuckyComet|noidea_11|timid_lark|talari.leo|kian_34|white_moose|breadstick47|xmurice2|EskoMila|Moss16|solarmaple|AutumnBear|wickeddust|lunarcomet|toriahez|gentle_pulse|rainy.mochi|LostPepper|ria_31|kian_89|kinoce_leaf|talion34|tunatun|Gonuno|rain14|ivan07|coffeecof|Felenouno|maker.taku|Parinoix|TinyBolt|dan-on|Jalethaki|YuraFelix|CloudyFinch|Shark92|murirouth|rustykey_8|henekxaux|Scout9|boro-on|Westthorn|Crow54|xAnya75|Timidbee|Dustyember|pixelkoi|littleMila4|Urbancookie|xVega45|jalaki87|anya.leo|distant.frost|velvet.peach|Tani12|xberece2|nalu_90|xElio39|ghostknight|brave_panda|stormpanda|hiKay0|doreo24|WindyLime|durilga.cody|KaniLake|ghostnote76|nalu13|iitekilajo2|sleepygecko|Duck42|ShyHill|RiaBoro|aki_62|selir|meredo|oneCookie|karenore|Hollowknight|rino_56|seleno|Renuanayr|Tesash|VladRamen|sam_25|vera_pulse|keno42|zoreyrvi|neondune"+
        "|Bittercedar|reneoola|kirayaeya|HollowGecko|vega22|heyDale1|rainywolf|loreove|henado_squid|Darkmochi|gonur_rivet|TomiLuca|vorayr70|urbanchai|runner.ryo|Fallenorbit|radio31|justoneok|Seriliari|tin33|durok|nerado|rain81|Merikoz|quietfinch|Jax60|zerioba|radiorad|blue.rune|SteelSoda|WinterOcean|lateagainjr|Poet9|imRamen|daydreamz|renon31|sam.ria|takekiena|solekilaaki|mochi64|okelelode2|Otter16|Lorushsiiz|anya.zuri|Cereoelo|Copperwasp|TaloMoss|cook.noa|mochiroll50|ashraccoon|UrbanMaple|taki_16|birok|yuma-jr|vxnalex2|xania|CosmicBear|beetle.teo|lowbattery_1|bread.tim|Northtuna|distant_wheel|foghorn17|rustykey54|plastic.spark|coffee_vega|vicorotor|Tinystone|Zekezula|hanursa50|Rainyorbit|ridge27|zuri.leo|mio.cody|Selia|hollow.bear|SilentOrbit|gonenve13|ZenDune|leo.rui|lunar.finch|valez_brew|weekenderv2|shy_maker|xLuca63|Ria84|Valve16|Zekakiveaz|mrTomi6|lane.taki|Anya32|marshmallowjr|Kelothvi|squid90|quiet.lynx|felimoli|inkink|marono95|teneri|Kirekiju"+
        "|vikana.zen|toseshith|luca.keno|xtorix2|vxkaluli2|tiger.mio|fox17|ryo_beetle|VenoRami|WindyRiver|Takiahas|elin.noki|oldwheel|belil|frosty_baker|plumplu|Darkfern|fedor42|Radio94|Westsesame|GoldenBerry|lostagain_18|theLino1|paper.rune|rusty_thorn|Mururotein|xKosa84|Vikilibeor|zerila|notStar|jolas|tinian|kelice|MidnightGear|ferathice|fero|badwifi_15|bitter.comet|kir_fox|sineyado|peraki|whitelynx|sorionre_wheel|cliffside24|squid_yano|salty_shard|timidocean|jax_97|itsYuki2|Noroz|mossmos|RainyPeach|frozen.lynx|paperboi31|old.lime|noPulse|Softrunner|maxbadger|juno_bolt|Neonfrog|maple_boro|orbit_jax|norunoki.lino|okirok2|Spookypoet|sam_66|kinidohi|mooncake|gonos|lostagain60|pilot_nico|snowmothx|silentdust|miko.finn|justVico7|paperboi33|cosmic.squid|modest.yak|Highlandmango|Midnightcomet|Bireri|retrobread|ModestCoffee|autumn_wasp|ranoshax|kani07|vikerige|ceriya_ghost|imLucio2|Rami89|shy.rain|salty.peach|Birisair|Vires|Northflame|wrench.yuma|earlymotor|random.fox|itsfine51|wild.tin"+
        "|suluza|toki_lark|hill_juno|zerolynx|deepsnail|Talaki|xRino98|fedor.teo|frosty.smith|Ladu|xRino13|silem.lina|RetroCedar|genix_ocean|zeroxlo_mochi|realValve|highland.tuna|realRunner|sandwitch40|sandwitch_3|blueant|rootbeertv|kay_78|pixel_tin|Hanian|thriftmechjr|lowkey_flame|xYuki48|Lodiz|cliffside39|Kani7|veneon.leo|xLane13|vorona86|lowkey.hill|yura.ciro|senadove87|little.raven|boro_rover|springsoda|noa_brew|moon_lane|drRider|quiet_rider|roma-ox|vikice85|lemontea19|zoya.mavi|vorionpe31|dusty.planet|Zekanami|breadbre|rainy.cricket|yano.kir|KitRice|slowchai|DaviDima|Mereki|yuki.leo|soluan|teneth|Moranaon|kikispring|bluerune|Jolori|spareboltjr|dark_cricket|moneyr37|midnight_duck|lowkeyridge|frog_kiki|misty.wolf|aki_22|west_drift|mila-jr|lowbattery83|Nalu24|noSasha1|roadkill47|rustyspoon_1|BitterOnion|moose20|kay_planet|tanisesame|peach.anya|vxdaleyrko2|Vokuz|feleri.cole|eren777|star_koda|taco_noa|kiki.yayo|sorascout|rami_80|Senino|RemiSmoke|midnight.orbit|distantmiso|SolarMoon|oranoxme2"+
        "|teafox_10|Noa48|busstop_2|duroce|felixscout|kay_58|talanazees|dale_leaf|xRino44|relik_drift|theTomi1|asa.roma|xKir75|vxvikila2|wasp61|DustyMaple|sleepy.gecko|dusk.planet|Sinariion|maple_esko|ciro1997|salusur|venur19|hollow_sailor|coal83|Distantscout|Tinymoss|xElio30|ink.zaki|Kenuro|mrDuck|Zoya20|Merik|fallen_valve|starfruitv2|meron|lunar_pepper|roadkillv2|LucaOtter|LunarFrost|Zenila|zokeri|kaleloaro|Lowkeymoss|eren1997|Dalix|wild.cricket|loreon.riko|sparetime96|brave_cook|Korilirieri|taco73|marosparrow|mistyrain|lorona_dune|CloudyMotor|early_rivet|Teneyavi|Palecook|dalal|pasha.fedor|littleInk|LuckyDuck|StaticMoon|hiddenink|Oldmoon|rainybee|ZenoTalo|saltyrune|xMiko81|puffballok|xzikorice2|Silverfern|broken.wolf|finn_75|GoldenWrench|kelazo|pasha_rider|maro99|frost89|rinen33|tani_27|lodeyr|KenoMiso|Nalu51|dontpanic30|Scout79|cedar63|maker_juno|imDima0|Kireth|Sailor59|Ranetheri|comet.arno|moose98|virizi31|peranaro|tekilkain|duskberry|bright.river"+
        "|Plum95|ghostmotor|turasze66|Nereceith|braverain|paletoast|misty_orbit|remi2005|fynn.ari|Keno61|xalonpu|Zaki29|KumiLuma|zuri-ok|ocean62|vxsiniyato2|lazy_shark|mischa.elio|moneyr|dontblink59|heyTaco|haninar|voriro_monk|ZeroWrench|Vorolizaosh|vxvirodoge2|slowriverv2|quiet_shark|fox89|Ilya51|goldenwheel|vera-ok|teaTimeok|heySparrow|jamjar_3|marshmallow_2|levi17|angrywolf|Pilot74|naru45|lost_clock|felayana|tekix|xLino32|henarayr|marocepe_wire|levi_77|talo-z|whiteplanet|salty.scout|plasticmango|hiThunder|Delikur|nori99|westwire|Urbancedar|Fallenbrew|frozenecho|early.rice|YukiMoose|Valonali|ZakiSpark|kelinovo96|vico_72|sereyr|windy.sparrow|genenoviila|bright_ghost|westcloud|LumaRunner|rustyspoon_3|skyhook11|dale_thorn|Zerofrost|frozen.hunter|gentleember|dontpanic_10|Viraroties|parali|finch_ren|CosmicGamer|dustytuna|xMavi74|iron_cricket|xLani60|Moninoix|raniya_thorn|Ocean10|torisoda|Rustyrune|iron.toast|busstop18|paperboitv|oporionke2|RainyRamen|IronCreek|bitter.radio|Paperwrench|moralzo_hill|Milino"+
        "|takum|Vico98|yoreonju|levi_rover|LowkeyCarrot|bario61|Gecko32|vera-jr|OddShark|sparetimetv|moriro|noRoma5|kai42|kiki_97|littleAri2|vokedoor|Gonulaili|finn01|karas|raninja.ciro|moss_dan|xFinn81|ciro.sora|vekuroceila|catnapx|felix_moon|koleri85|tesath73|foghorn_18|Morakieo|Kio60|midnight_wolf|veno-me|eli_87|kinadoha|lateagainx|zenoth38|TimDust|kayonion|virosbeiro|rustytoast_2|lunarcrow|lateagain|ganeir|kelerihean|justBear|vokela_gamer|hiLeno2|yuki07|imDale8|rustysparrow|raven66|Loderen|wild.wolf|SaltyFrost|heySmoke|fishstickjr|hidden_bread|Tarure|zoreliedo|Virezreeya|dust.boro|pixelmoon|Saltycreek|kelesh49|windycat|noFinn4|RamiYura|mochimoc|Renathmaen|ivan01|rian_48|nori-z|emiplanet|ari_67|xTomas94|tomas-gg|elin.nalu|xanixmo|neon.snail|luciomochi|Mistyant|notPlum|lunar.leaf|gonoceko78|fallencarrot|yorirux|julez|ladari|midnightonion|mango.yuma|quiet.drift|Perok|tinybeetle|Henix|YukiKimi|saltydust|thorntho|Frozenplum|gonalxauz"+
        "|lucky_rotor|yuma_30|cloudyrider|selakihaayr|pulish41|kareki41|Milir|fallenmoon|modestsmith|xJax90|ferisaro|littleember|tiredfern|karuanna44|Silverduck|dalilame|javi-on|silvercricket|bright.bolt|highland.echo|birer89|DuskMaple|teaandtoast17|Dorukeena|RedMoss|zenoce.koda|vlad_crow|MistyThunder|iinorek2|vekin|luckyberry|marula.yuki|TinyFrog|ember14|nareirseul|miner43|TeoEnzo|noMiner|kir_cloud|wicked.coffee|CleverRice|GreenMoth|borocrow|violet_dust|drKeno0|rustytoastgg|milkshake93|lodianta79|merenote_rain|calmercrow|imVeno8|sanope|Cosmicplanet|rokahare|Mavi10|noa_45|mrRyo2|westtoast|Highlandcomet|rustytoast34|tesia87|shy_river|silverwire|salty_peach|littleCrow|drift33|rider.lior|ErenWasp|GhostDuck|kinili|Noreo|tani_33|steel_squid|xLio14|veleyr|rain.felix|xveketh2|KosaPilot|hiMaro1|cook58|Redfrog|Kumi63|fynn-on|Fallenwolf|dark.carrot|vxtorecedu2|hotcocoaz|ZenMotor|joel13|marush|SteelRiver|renax30|flipflopx|rinacece|ashalloy|Violetcomet|jololaviin|iikenili2|lior04|tiger62"+
        "|AngryFox|YoriRen|pariyaush|polarbear_19|dustypilot|maxember|Springmiso|brightrover|Naria|otter_ria|geneno.lina|rune31|zmarervi2|arno.kai|raven_aki|cosmic.snail|lost_beetle|spookysquid|clever.shark|sulakiki_frog|RianGyro|Minithes|jori_chalk|javirune|teonova|deliromiino|noki_93|Ember50|soft_bee|QuietWolf|loril|serath23|deep.moth|bitter.wasp|minesh_rover|softbolt|Jax83|sparkspa|Shymaple|justSailor|odd_lark|kit.koda|Niko29|Kelelono|lazyrune|realSquid|thorn.boro|BrokenCricket|foxfox|feruro_lake|juliah|ErenAnya|KirMoose|hinair.ena|ZeroOnion|RisingWasp|kelino_baker|leobear|River43|highlandotter|brokenmoose|Tolor|longweekx|violetbear|Zorair|meresela|ErenNova|yardbirdv2|bitter_radio|lodido|RemiRen|ria-on|moruro_rotor|mosshead_18|deleki|zzororra2|Xaneyruth|Lunarradio|xLino26|jolum|yano.felix|dune.juno|RianYayo|Windymaple|vekaceva|ronece76|genali|dusk.cookie|zmonexve2|Hollowowl|fallenclock|Pepper24|ironnoodle|tesismi|fynn.eren|lynxlyn|windysparrow|jolul.mila|moreyrfe_smoke|fedor-z"+
        "|NokiInk|papercat47|pulul|rinece.kosa|slow_onion|NinaMax|moredo_rotor|Max25|Kaloth|spookyonion|tuna25|sanuli_carrot|iron.otter|noYura1|esko_33|rising_pilot|onion.yuki|odorena2|xEmi15|mellow_creek|lunarotter|runner94|roka_36|meraceori|Ranil|mooncake77|littleRoka7|sora.ben|Monurze|sodasod|fallencomet|sparetime_1|Vikonoox|BoroMochi|GreenPiston|lina_81|Dustyhill|brokenpilot|Belashas|Brokenberry|venarode.ben|quiet_carrot|Fox86|maroth|random_brew|kirazayr|selorba|Cole33|spring.wheel|papercat_4|brokensparrow|slow.valve|monk_zane|vico_ramen|heyLina9|Ari13|vikuxex|mango54|rising_spark|roneoesh|oneCarrot|marem|northstar|dale_61|lazyduck_13|oldtimer13|luma-ok|windyfox|bitter_wasp|planet18|korodo|monak|Talalkiath|spooky.cook|AsaBoro|Ranorox|kianbolt|Lunarmoss|GhostHare|relanas|turex|bitterhammer|TakuMavi|kit-jr|nalu-me|HungryTin|midnightotter|sanenpo|kelakian|noLane9|Shywheel|mrJax4|green.yak|belikela|Brokenmonk|JaviPepper|miko_moth|moth_kai|staticraven|lorayr88"+
        "|virila|vekeri_rider|karikvi.lucio|niko_20|ranath|jax-ok|senarine94|salispo|virim|toki_33|kio777|nalu.kian|feloth.aki|moondustx|noLeaf|kelez19|silarne_ant|sleepygecko_13|little.moss|bitter.wheel|ferayaado|miko_shark|lowbattery86|palecrow|narelsa75|fallenmonk|ink_kian|coal21|mothmot|PaperShard|lino2008|genaya|Chai76|kelecemu|LunarThorn|yuma1997|zane.lane|slowtrain89|vera_38|frost16|valve_leo|zoya.noki|quietbrew|feles.yayo|roka.nico|RikoRen|morimana|silos_spring|Kariyajaor|PaleGecko|misty_mochi|ash.mochi|milkshake63|Mistyink|torushlo|pingless94|Zekionion|duskramen|LuckyGyro|kenakme|cobaltmoon65|Toreshana|kimi-ox|meraz|hungry_alloy|golden.yak|papercat_6|voker|AutumnMoss|miso.kio|reliya80|Relayri|plasticcookie|Gamer73|Toseote|emi_scout|kio_69|calmer.ridge|velela|neon_miner|oneAnya6|KosaLina|Pepper46|lunarduck|xxalox2|hidden_taco|randomchalk|xKit33|Littlegamer|bitter_ink|miron.zen|RetroFox|Lunarghost|gentlepilot|modesttoast|hazyscout|cheapticketv2|hungry.spring|frozen_ridge|tim-me"+
        "|quietcricket|cerino36|lorir_wolf|kikitaco|Viriah|rising_nova|Yuki68|moraya|lodayr_radio|noki.jay|spookyriver|ranes28|xJuno71|static.moth|HazyLeaf|koda_39|badger85|vera2005|zuri_ant|vikokeon|vekush98|StormSesame|ElioCoal|nofuel89|breadstick87|Modestflame|slow.hunter|risingtuna|miren_baker|lodeth|barushuro|violetriver|kiruan|Darksesame|VioletGhost|Pilot88|kelaro86|takili|notLeo6|modestrice|Ledaz|veleshair|xnarith2|seriahveori|Baronoo|Kalonaion|LazyShark|duskmiso|rino_72|Miko92|mossmilkjr|frog_mio|SoraAnya|taku-z|Maple50|Bitterember|marshmallow_1|EskoKeno|darkrain|tomasbread|yayo_63|coffee.leno|silent_maker|TakiCreek|brave.thorn|LazyBerry|mossman_17|brewbre|noki_26|Anya95|lowkeyplanet|itsEmi5|Narunooli|meroth_clock|felix-on|imWheel|silver.cedar|Zika|luca04|LaneNina|ranulivo28|Max2|lino_58|kalunota|realRover|selokbael|Voraxair|tiredcarrot|Runner15|brightbolt|minian62|yuki99|hazysesame|yumacomet|hidden.coffee|xYuma25|tiger.keno|zane.mina|porimkior|vorena.elin"+
        "|pale.lark|Mireshula|sean.kimi|delothna|moss94|Viridoeya|roma-gg|saninoba42|reluno.ren|TimStar|Finn79|spark_remi|violet_stone|OddValve|TaniLeaf|tolo73|HazyBolt|bluehour_4|silentmoth|JaviCookie|Murayane|kiruro_shard|karushza|maradozi|ledeklo|Berry17|quietcreek|softserve30|hill_yura|Mavi96|retrobear|calmerlime|nereyr_rotor|ZaneCiro|odd.ink|burnt.crow|zane777|static_baker|dureirush|wildclock|zekeshum|soft_piston|snowmothok|Yano58|zenik|bitter.bolt|green.wasp|crayongg|xYano45|renishak|korik78|julayo.zaki|Kalonoex|dalush.lino|veleth_moth|dorish|Brighttuna|Yayo86|Angrysquid|nico2005|velvet.hill|Seniliori|lina2008|torodo84|silent.wasp|early_frog|MidnightAnt|ramenbowl_13|Baredozo|blue.gyro|ZeroMotor|softcomet|lodeth76|tesis55|hinuli|JaviKosa|KumiLuca|StaticTuna|tesiya.tori|lunartiger|kai_chai|velanar|asa_28|Kio27|Toliceu|mina.tomi|midnightfox|finch36|yorairzaush|DanFynn|broken_runner|salty_sparrow|DustyKnight|asa.rui|poet.vlad|ben1997|rinesh_finch|thriftmech_11|Ronaxoce|finn_hammer"+
        "|bright_badger|littleKir2|DistantFrog|VicoPulse|lunar_beetle|ria.zoya|Valixin|yura_44|virair20|tenez64|mirak47|Tosilaak|MaxMiso|wickedowl|Zenina|lowkey_star|genorki51|springpilot|Reliice|ZaneOrbit|zentin|southpoet|pinglessjr|veloth_moon|spring.dima|VegaMira|Mineyr|onemorev2|torek|minunobean|moralre|Spookytuna|HiddenComet|BluePiston|Frozenpilot|nova10|ramen.ben|suloli.rhea|deepcedar|hollow.raccoon|sugax|Suliyasaith|felohe.tori|Sinaleli|ghostbird_6|hunter_mavi|tolez|solarmochi|hollow.miner|milir_comet|Soda16|lynx_yayo|bororider|joelpeach|arno-z|Tekelosouro|keno-ok|BlackBrew|tomascoal|zeker_monk|teneli|linocedar|Jalushush|sora-go|enafinch|dustymonk|Burntpulse|alloyall|okeniroxa2|mareki44|Timidcat|moriroyo_ocean|NoaRover|puffball87|SlowHammer|jamjar_1|brew34|valum|lorido71|silver.coffee|burnt.heron|ciro_23|cricket_noki|rineir_spark|wolf73|rainy.bolt|retro_lynx|rian.zeno|tinfoil_9|zokaliili|bravecoffee|driftwoodx|Dusksquid|ilyasmoke|ryo-ok|plasticsmoke|random.shard|LuckyMoon|spookytaco|noa.fedor"
    ).split("|");
    private static function canonicalSeed(key:String):int {
        if(!key)return -1;
        var legacy:int=NAMES.indexOf(key);
        if(legacy>=0)return legacy;
        var numeric:Array=/^([A-Za-z]+) \d+$/.exec(key);
        if(numeric){legacy=NAMES.indexOf(numeric[1]);if(legacy>=0)return legacy;}
        var match:Array=/^([A-Za-z]+)-A(\d{3})$/.exec(key);
        if(match){
            var serial:int=int(match[2]);
            if(serial>=1&&serial<=150&&newKey(serial)==key)return NAMES.length+serial-1;
        }
        return virtualSeed(key);
    }
    public static function displayNick(name:String):String {
        if(!name||name.indexOf("BOT: ")!=0)return name;
        var key:String=name.substr(5),seed:int=canonicalSeed(key);
        return seed>=0&&seed<DISPLAY_NICKS.length?String(DISPLAY_NICKS[seed]):key;
    }
    // Old ranked replays stored the already rendered name (without BOT:).
    // Prefer the actual canonical identity in the settled history row, not
    // the replay's old snapshot label. If identity is absent, only resolve
    // an exact legacy/canonical key in this ranked-only replay path.
    public static function replayNick(opponent:*,captured:String):String {
        var key:String=opponent is String?String(opponent):"";
        if(key.indexOf("BOT: ")==0&&canonicalSeed(key.substr(5))>=0)return displayNick(key);
        if(!key&&captured){
            if(captured.indexOf("BOT: ")==0)return displayNick(captured);
            var seed:int=canonicalSeed(captured);
            if(seed>=0&&seed<DISPLAY_NICKS.length)return String(DISPLAY_NICKS[seed]);
        }
        return captured;
    }
    private static function newKey(serial:int):String {
        var digits:String="000"+String(serial);
        return NAMES[(serial-1)%NAMES.length]+"-A"+digits.substr(digits.length-3);
    }
    private static function validProgress(v:*):Boolean {
        var n:Number=Number(v);return v!=null&&isFinite(n)&&n==Math.floor(n)&&n>=1&&n<=125;
    }
    private static function validRow(row:Object):Boolean {
        if(!row||!validProgress(row.progress)||row.seed==null)return false;
        var seed:Number=Number(row.seed);
        return isFinite(seed)&&seed==Math.floor(seed)&&seed>=0&&seed<BOT_COUNT;
    }
    // Local simulated profile level is deterministic and monotonic; it is
    // display metadata only, not a native stat modifier or an online profile.
    private static function levelFor(row:Object):uint {
        return uint(Math.max(1,Math.min(250,1+Math.floor(Number(row.progress)*1.9)+int(row.seed)%7)));
    }
    private static function ensureLevel(row:Object):void {
        var level:Number=row.hasOwnProperty("level")?Number(row.level):0;
        if(!isFinite(level)||level<1||level>250||level!=Math.floor(level))row.level=levelFor(row);
        if(!isFinite(Number(row.streak)))row.streak=0;
    }
    // v1's eight local rivals keep their existing progress/history. Seed
    // six stable new identities in each exact native rank band, once only.
    // Background ranking activity is explicitly aggregate local simulation;
    // real guest-match history retains the existing transaction.
    public static function ensure(s:Object):void {
        if(s.rivals&&s.rivals.version==2&&s.rivals.rows){
            for each(var existing:Object in s.rivals.rows)if(validRow(existing))ensureLevel(existing);
            return;
        }
        var dm:Object=data(),band:Array=[];
        for(var rank:int=1;rank<=25;rank++){
            var lo:uint=dm.getLadderProgressBaseByRank(rank),hi:uint=dm.getLadderProgressMaxByRank(rank);
            if(lo<1||hi>125||lo>hi||dm.getLadderRankByProgress(lo)!=rank||dm.getLadderRankByProgress(hi)!=rank)
                throw Error("Native local rank table unavailable");
            band.push([lo,hi]);
        }
        var prior:Object=s.rivals&&s.rivals.rows?s.rivals.rows:null,rows:Object={};
        if(prior)for(var old:String in prior)rows[old]=prior[old];
        for(var i:int=0;i<NAMES.length;i++){
            var legacy:String=NAMES[i];
            if(!rows[legacy])rows[legacy]={progress:bound(s.progress+2*(i-3)),wins:0,losses:0};
            rows[legacy].seed=i;
        }
        for(rank=1;rank<=25;rank++)for(var j:int=0;j<BOTS_PER_RANK;j++){
            var serial:int=(rank-1)*BOTS_PER_RANK+j+1,key:String=newKey(serial);
            var bounds:Array=band[rank-1];
            var progress:int=int(bounds[0])+int(Math.round((Number(bounds[1])-Number(bounds[0]))*j/(BOTS_PER_RANK-1)));
            if(!rows[key])rows[key]={progress:progress,wins:0,losses:0,seed:NAMES.length+serial-1};
        }
        for each(var current:Object in rows)if(validRow(current))ensureLevel(current);
        s.rivals={version:2,rows:rows};
        // A fresh ledger may have old history; v1 already includes it.
        if(!prior&&s.history is Array)for each(var h:Object in s.history){
            if(h&&(h.result=="win"||h.result=="loss"))applyResult(s,String(h.opponent),h.result=="win",int(h.format));
        }
    }
    private static function keyFor(s:Object,opponent:String):String {
        if(!opponent||opponent.indexOf("BOT: ")!=0||!s.rivals||!s.rivals.rows)return null;
        var key:String=opponent.substr(5);
        if(s.rivals.rows.hasOwnProperty(key)||virtualSeed(key)>=FIRST_VIRTUAL)return key;
        // Resolve previous numeric match suffixes to the original legacy row.
        var match:Array=/^BOT: ([A-Za-z]+)(?: \d+)?$/.exec(opponent);
        return match&&NAMES.indexOf(match[1])>=0?String(match[1]):null;
    }
    public static function rivalProgress(s:Object,opponent:String):uint {
        ensure(s);
        var key:String=keyFor(s,opponent),row:Object=lookup(s,data(),key);
        return validRow(row)?uint(row.progress):0;
    }
    // Prefer a scheduled local profile of exactly the guest rank; bounded on-demand refill otherwise.
    // Stable sorted keys + match sequence rotate them; avoid immediate repeat
    // when at least two comparable rivals exist. No rank mutation to match.
    private static var populationScreen:Object,populationState:Object,populationKey:String="";
    public static function preparePopulation(s:Object,dm:Object,now:Number):void {
        ensure(s);LocalArenaPopulation.sync(s,dm,now,FIRST_VIRTUAL,VIRTUAL_COUNTS,virtualKey,virtualRow,validRow,LocalArena.progressAfter,levelFor);
    }
    public static function populationSummary(s:Object,dm:Object,now:Number):Object {
        return LocalArenaPopulation.summary(s,dm,now,validRow);
    }
    public static function refreshPopulationLobby(screen:Object,dm:Object,s:Object,force:Boolean=false):void {
        if(!screen||!s||s.pending||LocalArenaMatch.active)return;
        var now:Number=new Date().time,key:String=String(Math.floor(now/3600000))+":"+s.sequence;
        if(!force&&populationScreen===screen&&populationState===s&&populationKey==key)return;
        preparePopulation(s,dm,now);var pop:Object=populationSummary(s,dm,now);
        // One original-style activity counter. Use the existing simulated
        // ready schedule, never the static total roster or a live-user claim.
        var field:TextField=screen.txtPlayersInLobby as TextField;
        if(!field)return;
        var fmt:TextFormat=field.defaultTextFormat;
        field.text="ONLINE: "+pop.ready;
        field.setTextFormat(fmt);
        while(field.textWidth>field.width-6&&Number(fmt.size)>9){
            fmt.size=Number(fmt.size)-1;field.setTextFormat(fmt);
        }
        field.visible=true;
        if(dm.runAsMobile)screens().createMultipleTextsBitmap("menuMultiPlayerLadder_txtPlayersInLobby",[field],"",screen);
        populationScreen=screen;populationState=s;populationKey=key;
    }
    public static function select(s:Object,dm:Object,sequence:uint):Object {
        var now:Number=new Date().time;
        preparePopulation(s,dm,now);
        if(!validProgress(s.progress))return null;
        var ownRank:int=dm.getLadderRankByProgress(s.progress),pool:Array=[];
        for(var key:String in s.rivals.rows){
            var row:Object=s.rivals.rows[key];
            if(!validRow(row)||dm.getLadderRankByProgress(row.progress)!=ownRank||!LocalArenaPopulation.ready(int(row.seed),ownRank,now))continue;
            pool.push({nick:"BOT: "+key,progress:uint(row.progress),seed:uint(row.seed),level:uint(row.level)});
        }
        if(!pool.length){
            // Invite a same-rank simulated rival on demand when its normal
            // schedule has no ready rows; if the entire rank is exhausted,
            // first commit a bounded local qualifying batch. No cross-rank
            // guest match and no changes to guest rank or wallet.
            for(key in s.rivals.rows){
                row=s.rivals.rows[key];
                if(validRow(row)&&dm.getLadderRankByProgress(row.progress)==ownRank)
                    pool.push({nick:"BOT: "+key,progress:uint(row.progress),seed:uint(row.seed),level:uint(row.level)});
            }
            if(!pool.length&&LocalArenaPopulation.refillRank(s,dm,ownRank,validRow,LocalArena.progressAfter,levelFor))
                for(key in s.rivals.rows){
                    row=s.rivals.rows[key];
                    if(validRow(row)&&dm.getLadderRankByProgress(row.progress)==ownRank)
                        pool.push({nick:"BOT: "+key,progress:uint(row.progress),seed:uint(row.seed),level:uint(row.level)});
                }
            if(!pool.length)throw Error("No local rival ready at your rank. Try later.");
        }
        pool.sortOn("nick");
        if(pool.length>1&&s.history is Array&&s.history.length){
            var last:String=keyFor(s,String(s.history[s.history.length-1].opponent));
            if(last)for(var i:int=0;i<pool.length;i++)if(pool[i].nick=="BOT: "+last){pool.splice(i,1);break;}
        }
        // A prime stride below the exact 53-bit Number precision bound
        // spreads early matches over the whole sorted same-rank cohort,
        // instead of repeatedly selecting the first alphabetical handles.
        // Stable across retry/restart; previous actual rival still excluded.
        var slot:int=int((Number(sequence)*104729+Number(ownRank)*15485863)%pool.length);
        return pool[slot];
    }
    // Read-only candidate sample from the already prepared same-rank
    // league. Never call select/sync/ensure, materialize identities, change
    // rank/history or reserve a match for the cosmetic shadow animation.
    public static function previewRows(s:Object,dm:Object,excludedSeed:uint,now:Number):Array {
        var pool:Array=[],ready:Array=[],seen:Object={};
        if(!s||!s.rivals||!s.rivals.rows||!validProgress(s.progress))return pool;
        var rank:int=dm.getLadderRankByProgress(s.progress);
        for each(var row:Object in s.rivals.rows){
            if(!validRow(row)||uint(row.seed)===excludedSeed||seen[row.seed]||dm.getLadderRankByProgress(row.progress)!==rank)continue;
            seen[row.seed]=true;
            var level:Number=Number(row.level);
            if(!isFinite(level)||level<1||level>250||level!==Math.floor(level))level=levelFor(row);
            var view:Object={seed:uint(row.seed),progress:uint(row.progress),level:uint(level)};
            if(LocalArenaPopulation.ready(int(row.seed),rank,now))ready.push(view);else pool.push(view);
        }
        var result:Array=[];
        // Sample without replacement. Bound cost before consulting the live
        // imported-catalog validator; ready shadows first, same-rank reserve
        // shadows second if the ready cohort is unusually small.
        for each(var source:Array in [ready,pool]){
            while(source.length&&result.length<24){
                var slot:int=int(Math.random()*source.length);
                result.push(source.splice(slot,1)[0]);
            }
        }
        return result;
    }
    private static function applyResult(s:Object,opponent:String,playerWon:Boolean,playedFormat:int=0):void {
        var key:String=keyFor(s,opponent),r:Object=lookup(s,data(),key);
        if(!validRow(r))return;
        if(!s.rivals.rows.hasOwnProperty(key))s.rivals.rows[key]=r;
        if(playerWon){r.losses++;r.streak=Math.min(0,r.streak)-1;}
        else {r.wins++;r.streak=Math.max(0,r.streak)+1;}
        var protectionFormat:int=(playedFormat==1||playedFormat==2||playedFormat==3)?playedFormat:int(s.topFormat);
        r.progress=LocalArena.progressAfter(int(r.progress),int(r.streak),!playerWon,protectionFormat);
        if(!playerWon)r.level=Math.max(uint(r.level),levelFor(r));
    }
    // Existing high-water match guard owns settlement. Migrate once without
    // replaying an already-migrated v1 ledger or counting a fresh history twice.
    public static function record(s:Object,opponent:String,playerWon:Boolean,playedFormat:int=0):void {
        var fresh:Boolean=!s.rivals||!s.rivals.rows;
        ensure(s);if(fresh)return;
        applyResult(s,opponent,playerWon,playedFormat);
    }
    private static var localRows:Object={};
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    public static function open(screen:Object):void {
        if(LocalArenaMatch.active)return;
        var dm:Object=data(),s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s)return;
        preparePopulation(s,dm,new Date().time);
        var rows:Array=[{nick:"YOU",progress:int(s.progress),wins:int(s.wins),losses:int(s.losses),local:true}];
        for(var name:String in s.rivals.rows) {
            var r:Object=s.rivals.rows[name];if(!validRow(r))continue;
            rows.push({nick:"BOT: "+name,progress:int(r.progress),wins:int(r.wins),losses:int(r.losses),seed:uint(r.seed),level:uint(r.level),local:false,
                simulatedRankedWins:uint(r.simulatedRankedWins),simulatedRankedLosses:uint(r.simulatedRankedLosses),
                simulatedPracticeWins:uint(r.simulatedPracticeWins),simulatedPracticeLosses:uint(r.simulatedPracticeLosses)});
        }

        rows.sort(function(a:Object,b:Object):Number {
            if(a.progress!=b.progress)return b.progress-a.progress;
            return a.nick<b.nick?-1:a.nick>b.nick?1:0;
        });
        // Native leaderboard renderer expects typed rows, in-memory only.
        var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMPlayerRankingListData") as Class;
        var list:Object={};localRows={};
        var own:int=0;
        for(var pos:int=0;pos<rows.length;pos++)if(rows[pos].local){own=pos;break;}
        // Global placement is accurate, but instantiate at most 101 native
        // UI rows: first 50 plus 25 neighbours on each side of the guest.
        for(var i:int=0;i<rows.length;i++){
            if(i>=50&&Math.abs(i-own)>25)continue;
            var row:Object=rows[i],item:Object=new C(),id:Number=row.local?dm.userID:91000+row.seed;
            if(!row.local&&row.seed>=FIRST_VIRTUAL)id=192000+row.seed;
            item.playerID=id;item.playerName=row.local?row.nick:displayNick(row.nick);item.overallRank=i+1;
            item.ladderProgress=row.progress;item.arenaPoints=row.progress;
            item.level=row.local?dm.myProfile.level:row.level;item.isOnline=false;
            list[id]=item;localRows[id]=row;
        }
        dm.rankingList_weekly=list;
        dm.rankingList_online={};
        // Native CLANS list includes only an actually created offline clan.
        // Ghosts are roster members, not fabricated ranked points or online users.
        dm.clanMaxMembers=24; // current original capture and existing local clan cap
        dm.clansRankingList={};
        var clan:Object=dm.guestSharedObject.data.mechLocalClan;
        if(clan&&clan.version==1&&clan.members is Array&&String(clan.name).length>=3){
            var Clan:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMClanRankingListData") as Class;
            var typed:Object=new Clan();typed.clanID=92000;typed.rank=1;typed.clanName=String(clan.name);
            typed.leaderName="YOU";typed.leaderID=dm.userID;typed.members=Math.min(24,clan.members.length+1);
            typed.arenaPoints=s.progress;typed.ladderProgress=s.progress;typed.flag="";
            dm.clansRankingList[typed.clanID]=typed;
            localRows[typed.clanID]={clan:true,nick:typed.clanName,progress:s.progress,members:typed.members};
        }
        screens().screenTransitionsManager.communityRankingListClicked(true,false);
    }
    public static function decorate(screen:Object):void {
        // Local weekly countdown; neither remote reset nor official standings.
        var dm:Object=data(),s:Object=dm.guestSharedObject.data.mechLocalArena,pop:Object=populationSummary(s,dm,new Date().time);
        screen.txtTitle.text=screen.getRankingType()=="clans"?"CLAN RANKING":"RIVALS: "+pop.count;
        LocalArenaSeason.refreshLeague(screen);
        screen.btnClans.enableMe();screen.mcShowOnline.visible=screen.getRankingType()!="clans";
        screen.mcShowOnline.mouseEnabled=false;screen.mcShowOnline.mouseChildren=false;screen.mcShowOnline.alpha=0.5;
        screen.btnPrizeList.visible=true;screen.txtPrizeList.visible=true;
        if(data().runAsMobile){
            var sm:Object=screens();
            sm.createMultipleTextsBitmap("rankingList_title",[screen.txtTitle],"",screen);
            sm.createMultipleTextsBitmap("rankingList_countdown",[screen.txtCountdown],"",screen);
        }
    }
    public static function inspect(id:Number):void {
        var r:Object=localRows[id];if(!r)return;
        if(r.clan){screens().screenConfirmation.displayCustomMessage(r.nick+"<BR>"+r.members+"/24 local members<BR>Offline clan, no live ranking.");return;}
        screens().screenConfirmation.displayCustomMessage(displayNick(r.nick)+"<BR>Rank "+data().getLadderRankByProgress(r.progress)+" • Progress "+r.progress+"/125<BR>"+r.wins+" W / "+r.losses+" L<BR>Local records; aggregate simulation: "+(uint(r.simulatedRankedWins)+uint(r.simulatedRankedLosses))+" ranked, "+(uint(r.simulatedPracticeWins)+uint(r.simulatedPracticeLosses))+" practice.");
    }
}
}
