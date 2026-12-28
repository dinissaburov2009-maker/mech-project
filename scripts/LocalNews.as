package {
import flash.utils.getDefinitionByName;

// Native NEWS screen with truthful local release notes only. No official
// announcements, shop sale, image download, URL, or fictitious season result.
public class LocalNews {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const KEY:String="mechLocalNews";
    // v111 exact integrated review commit timestamp, UTC.
    private static const RELEASE:uint=1798429330;
    private static const DURATION:uint=315360000;
    private static var seededProfile:Object,seededHandler:Object,seededLanguage:int=-1;
    private static var shownScreen:Object,shownProfile:Object;
    private static var title:String="";
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    public static function guest(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&(dm.gameType==1||dm.gameType==2);
    }
    private static function postTutorial(dm:Object):Boolean {
        return guest(dm)&&!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    private static function seen(dm:Object):uint {
        var row:*=dm.guestSharedObject.data[KEY];
        if(row===undefined)return 0;
        if(!row||row.version!==1||!(row.seen is Number)||row.seen!=Math.floor(row.seen)||row.seen<0||row.seen>4294967295)throw Error("Invalid local news state");
        return uint(row.seen);
    }
    private static function entries(language:int):Array {
        var russian:Boolean=language==3;
        title=russian?"v111 — Офлайн-обновление":"v111 — Local update";
        var text:String=russian?
            "Исправлено отображение опыта и загрузка гостевого профиля с шестью слотами. Добавлены ежедневные задания и награды за победы в арене. Улучшены выдача золота и опыта на карте кампании и интерфейс фабрики.<BR><BR>Это новости нашей локальной версии, не официальный сервер SuperMechs.":
            "XP display and guest loading with six mech slots improved. Daily quests and ranked-win achievements added. Campaign map Gold/XP display and factory interface improved.<BR><BR>These are local-build release notes, not official SuperMechs server announcements.";
        return [{newsID:111,dataID:0,priority:0,newsTitle:title,newsText:text,imageUrl:"",newsPageLink:"",
            startDate:RELEASE,duration:DURATION,sticky:0,category:0,clickTarget:0,clickTargetItemID:0,platform:0,languageID:0}];
    }
    // Called at the exact native explicit NEWS transition. The existing
    // renderer still owns pages, visual assets, back navigation and new badge.
    public static function prepare(dm:Object):Boolean {
        if(!guest(dm))return true; // preserve the native online path
        if(!postTutorial(dm))return false;
        try{
            var p:Object=dm.myProfile,h:Object=dm.newsHandler,lang:int=int(dm.languageID);
            if(!h)return false;
            if(seededProfile!==p||seededHandler!==h||seededLanguage!=lang||!h.hasNews()){
                shownScreen=null;shownProfile=null;
                p.lastNewsID=seen(dm);
                // Reset only the local handler's old-session marker before
                // seeding the sole curated regular note; no server call.
                h.newsDisplayed();h.resetNewsDisplayedThisSession();
                h.setNews(entries(lang),null);
                seededProfile=p;seededHandler=h;seededLanguage=lang;
            }
            return h.hasNews();
        }catch(e:Error){seededProfile=null;seededHandler=null;trace("Local news open",e.message);return false;}
        return false;
    }
    // Do not acknowledge merely by clicking menu or loading data. The
    // actual native text must be visible and tied to the same guest profile.
    public static function rendered(screen:Object):void {
        try{
            var dm:Object=data();
            if(!postTutorial(dm)||seededProfile!==dm.myProfile||!screen||!screen.visible||
               !screen.txtNews||String(screen.txtNews.text).indexOf(title)<0||!title.length)return;
            shownScreen=screen;shownProfile=dm.myProfile;
        }catch(e:Error){trace("Local news rendered",e.message);}
    }
    public static function closed(screen:Object):void {
        if(!screen||shownScreen!==screen)return;
        var profile:Object=shownProfile;shownScreen=null;shownProfile=null;
        try{
            var dm:Object=data();
            if(!postTutorial(dm)||dm.myProfile!==profile||seededProfile!==profile)return;
            var old:uint=seen(dm);
            if(old>=RELEASE)return;
            var root:Object=dm.guestSharedObject.data,prior:*=root[KEY];
            try{
                root[KEY]={version:1,seen:RELEASE};
                if(dm.guestSharedObject.flush()!="flushed"||seen(dm)!=RELEASE)throw Error("News read marker save failed");
                dm.myProfile.lastNewsID=RELEASE;
            }catch(e:Error){
                if(prior===undefined)delete root[KEY];else root[KEY]=prior;
                try{dm.guestSharedObject.flush();}catch(rollback:Error){}
                // Native newsDisplayed clears the ephemeral badge. Reseed
                // from durable state next time rather than hiding unread.
                seededProfile=null;seededHandler=null;
                trace("Local news read rollback",e.message);
            }
        }catch(outer:Error){seededProfile=null;seededHandler=null;trace("Local news close",outer.message);}
    }
}
}
