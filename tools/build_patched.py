#!/usr/bin/env python3
"""Собирает заглушки ANE (Apache Flex mxmlc) и вшивает их DoABC в оригинальный SWF.
Код игры не перекомпилируется. Результат: out/patched.swf."""
import os, re, struct, subprocess, sys, tarfile, urllib.request, zlib

SRC_SWF = "raw_assets/bmmClientCC.swf"
OUT_SWF = "out/patched.swf"
SCRIPTS = "extracted/bmmClientCC/scripts"
WORK = "flex"
STUBS = WORK + "/stubs"
SDK = WORK + "/apache-flex-sdk-4.16.1-bin"
SDK_URLS = [
    "https://downloads.apache.org/flex/4.16.1/binaries/apache-flex-sdk-4.16.1-bin.tar.gz",
    "https://archive.apache.org/dist/flex/4.16.1/binaries/apache-flex-sdk-4.16.1-bin.tar.gz",
]
PG_URL = ("https://raw.githubusercontent.com/nexussays/playerglobal/"
          "fef560243029214656d83fc673be0267a1ea0816/30.0/playerglobal.swc")

CLASSES = {}


def cls(full, body, base="", imports=(), dynamic=False):
    pkg, _, name = full.rpartition(".")
    imp = "".join("import %s;\n" % i for i in imports)
    CLASSES[full] = "package %s {\n%spublic %sclass %s %s {\n%s\n}\n}\n" % (
        pkg, imp, "dynamic " if dynamic else "", name,
        "extends " + base if base else "", body)


def consts(**kw):
    return "".join('public static const %s:String="%s";\n' % kv for kv in kw.items())


def event(full, fields="", **kw):
    name = full.rpartition(".")[2]
    cls(full, consts(**kw) + fields +
        "public function %s(t:String,b:Boolean=false,c:Boolean=false){super(t,b,c);}" % name,
        "Event", ["flash.events.Event"])


ED = ["flash.events.EventDispatcher"]
DQ = "com.distriqt.extension."

# общий объект-сервис: методы-пустышки навешиваются динамически
cls("stubs.Svc", "public static function noop(...a):*{return null;}\n"
    "public static function no(...a):Boolean{return false;}", "EventDispatcher", ED, True)
SI = ED + ["stubs.Svc"]

# AppsFlyer
cls("AppsFlyerInterface",
    "public function registerConversionListener(...a):void{}\n"
    "public function setCurrency(...a):void{}", "EventDispatcher", ED, True)
event("AppsFlyerEvent", "public var data:String;\n",
      INSTALL_CONVERSATION_DATA_LOADED="installConversionDataLoaded",
      INSTALL_CONVERSATION_FAILED="installConversionFailed",
      ATTRIBUTION_FAILURE="attributionFailure",
      APP_OPEN_ATTRIBUTION="appOpenAttribution")

# distriqt
cls(DQ + "application.Application",
    "private static var s:Svc;\n"
    "public static const isSupported:Boolean=false;\n"
    "public static function init(...a):void{}\n"
    "public static function get service():Svc{if(!s){s=new Svc();s.setStage=Svc.noop;"
    "s.display={setDisplayMode:Svc.noop};s.keyboard={init:Svc.noop};}return s;}", imports=SI)
cls(DQ + "application.display.DisplayMode", consts(IMMERSIVE="immersive", NORMAL="normal"))
cls(DQ + "permissions.Permissions",
    "private static var s:Svc;\n"
    "public static const isSupported:Boolean=false;\n"
    "public static function init(...a):void{}\n"
    "public static function get service():Svc{if(!s){s=new Svc();s.setPermissions=Svc.noop;}return s;}",
    imports=SI)
cls(DQ + "googleidentity.GoogleIdentity",
    "private static var s:Svc;\n"
    "public static const isSupported:Boolean=false;\n"
    "public static function init(...a):void{}\n"
    "public static function get service():Svc{if(!s){s=new Svc();s.setup=Svc.noop;s.signIn=Svc.noop;"
    "s.signInSilently=Svc.noop;s.signOut=Svc.noop;s.getToken=Svc.noop;s.isSignedIn=Svc.no;}return s;}",
    imports=SI)
cls(DQ + "googleidentity.GoogleIdentityOptions", consts(DEFAULT_GAMES_SIGN_IN="games"))
cls(DQ + "googleidentity.GoogleIdentityOptionsBuilder",
    "public function GoogleIdentityOptionsBuilder(...a){}\n" +
    "".join("public function %s(...a):*{return this;}\n" % m for m in (
        "requestIdToken", "requestEmail", "requestProfile", "requestServerAuthCode",
        "setAndroidServerClientID", "setClientID", "setServerClientID")) +
    "public function build():*{return null;}")
event(DQ + "googleidentity.events.GoogleIdentityEvent",
      "public var user:Object;public var errorCode:int;public var error:String;\n",
      SETUP_COMPLETE="setupComplete", SIGN_IN="signIn", SIGN_OUT="signOut",
      ERROR="error", TOKEN_UPDATED="tokenUpdated", TOKEN_FAILED="tokenFailed")

# AIR
cls("flash.desktop.NativeApplication",
    "private static var s:NativeApplication;\n"
    "public static function get nativeApplication():NativeApplication{if(!s)s=new NativeApplication();return s;}\n"
    "public var systemIdleMode:String;public var executeInBackground:Boolean;\n"
    "public function get applicationID():String{return 'supermechs';}\n"
    "public function get applicationDescriptor():XML{return new XML("
    "'<application xmlns=\"http://ns.adobe.com/air/application/32.0\">"
    "<id>supermechs</id><versionNumber>1.0.0</versionNumber></application>');}\n"
    "public function exit(...a):void{}", "EventDispatcher", ED)
cls("flash.desktop.InvokeEventReason",
    consts(LOGIN="login", NOTIFICATION="notification", OPEN_URL="openUrl", STANDARD="standard"))
cls("flash.desktop.SystemIdleMode", consts(KEEP_AWAKE="keepAwake", NORMAL="normal"))
event("flash.events.InvokeEvent", "public var reason:String;public var arguments:Array=[];\n",
      INVOKE="invoke")


def usage_report():
    """Что игра вызывает у заглушек: чтобы дописать недостающее без чтения больших файлов."""
    pats = [r"\bafInterface\.\w+", r"\bAppsFlyer\w+\.\w+",
            r"\b(?:Application|Permissions|GoogleIdentity|Core|ApplicationRater)\.service(?:\.\w+){1,2}",
            r"\b(?:Application|Permissions|Core|ApplicationRater|Device|InAppBilling|Notifications|IronSource)\.\w+(?:\.\w+)?",
            r"\bNativeApplication\.nativeApplication\.\w+"]
    found = {}
    for root, _, files in os.walk(SCRIPTS):
        for f in files:
            if not f.endswith(".as"):
                continue
            text = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
            for p in pats:
                for m in re.finditer(p, text):
                    if not text[:m.start()].endswith("extension."):
                        found.setdefault(m.group(0), set()).add(f)
    with open("reports/stub_usage.txt", "w", encoding="utf-8") as out:
        for k in sorted(found):
            out.write("%s  (%s)\n" % (k, ", ".join(sorted(found[k])[:3])))


def u30(b, p):
    v = shift = 0
    while True:
        c = b[p]
        p += 1
        v |= (c & 127) << shift
        shift += 7
        if not c & 128 or shift > 28:
            return v, p


def interface_members(abc):
    """Из пула констант ABC: обращения вида 'пакет:Интерфейс::член'."""
    p = 4
    for _ in range(2):  # int, uint
        n, p = u30(abc, p)
        for _ in range(max(n - 1, 0)):
            _, p = u30(abc, p)
    n, p = u30(abc, p)
    p += 8 * max(n - 1, 0)
    n, p = u30(abc, p)
    strings = [""]
    for _ in range(max(n - 1, 0)):
        size, p = u30(abc, p)
        strings.append(abc[p:p + size].decode("utf-8", "replace"))
        p += size
    n, p = u30(abc, p)
    spaces = [""]
    for _ in range(max(n - 1, 0)):
        name, p = u30(abc, p + 1)
        spaces.append(strings[name])
    n, p = u30(abc, p)
    sets = [[]]
    for _ in range(max(n - 1, 0)):
        count, p = u30(abc, p)
        items = []
        for _ in range(count):
            x, p = u30(abc, p)
            items.append(spaces[x])
        sets.append(items)
    n, p = u30(abc, p)
    found = {}
    for _ in range(max(n - 1, 0)):
        kind = abc[p]
        p += 1
        nss, name = [], ""
        if kind in (0x07, 0x0D):
            ns, p = u30(abc, p)
            x, p = u30(abc, p)
            nss, name = [spaces[ns]], strings[x]
        elif kind in (0x09, 0x0E):
            x, p = u30(abc, p)
            s, p = u30(abc, p)
            nss, name = sets[s], strings[x]
        elif kind in (0x0F, 0x10, 0x1B, 0x1C):
            _, p = u30(abc, p)
        elif kind == 0x1D:
            _, p = u30(abc, p)
            count, p = u30(abc, p)
            for _ in range(count):
                _, p = u30(abc, p)
        for ns in nss:
            if ":" in ns and ns.startswith(("com.distriqt.", "org.kin.")):
                found.setdefault(ns, set()).add(name)
    return found


def make_interfaces():
    """Интерфейсы Application ANE: объект-пустышка должен их реализовать."""
    found = {}
    for code, _, data in read_swf(SRC_SWF)[2]:
        if code == 82:
            data = data[data.index(b"\0", 4) + 1:]
        if code in (72, 82):
            for k, v in interface_members(data).items():
                found.setdefault(k, set()).update(v)
    app = DQ + "application.Application"
    for ns in sorted(found):
        members = sorted(found[ns])
        print("интерфейс", ns, members)
        if not ns.startswith(DQ + "application"):
            continue
        pkg, name = ns.split(":")
        full, impl = pkg + "." + name, "stubs.Impl" + name
        CLASSES[full] = "package %s {\npublic interface %s {\n%s}\n}\n" % (
            pkg, name, "".join("function %s(...a):*;\n" % m for m in members))
        CLASSES[impl] = "package stubs {\nimport %s;\npublic class Impl%s implements %s {\n%s}\n}\n" % (
            full, name, name,
            "".join("public function %s(...a):*{return null;}\n" % m for m in members))
        for member, prop in (("setDisplayMode", "display"), ("init", "keyboard")):
            if member in members:
                CLASSES[app] = CLASSES[app].replace(
                    "s.%s={%s:Svc.noop}" % (prop, member), "s.%s=new %s()" % (prop, impl))


def fetch(urls, path):
    for u in urls:
        try:
            print("качаю", u, flush=True)
            urllib.request.urlretrieve(u, path)
            return
        except Exception as e:
            print("  не вышло:", e)
    sys.exit("не скачалось: " + path)


def compile_stubs():
    os.makedirs(STUBS, exist_ok=True)
    for full, code in CLASSES.items():
        path = STUBS + "/" + full.replace(".", "/") + ".as"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write(code)
    imports = "".join("import %s;\n" % c for c in CLASSES if "." in c)
    open(STUBS + "/StubsMain.as", "w").write(
        "package {\nimport flash.display.Sprite;\n%spublic class StubsMain extends Sprite {\n"
        "public function StubsMain(){var a:Array=[%s];}\n}\n}\n"
        % (imports, ",".join(CLASSES)))
    if not os.path.isdir(SDK):
        fetch(SDK_URLS, WORK + "/sdk.tar.gz")
        tarfile.open(WORK + "/sdk.tar.gz").extractall(WORK)
    pg = WORK + "/playerglobal.swc"
    if not os.path.exists(pg):
        fetch([PG_URL], pg)
    sys.stdout.flush()
    subprocess.run(
        ["java", "-jar", SDK + "/lib/mxmlc.jar", "+flexlib=" + SDK + "/frameworks",
         "-load-config=", "-external-library-path=" + pg, "-target-player=30.0",
         "-source-path=" + STUBS, "-output=" + WORK + "/stubs.swf", STUBS + "/StubsMain.as"],
        check=True)


def read_swf(path):
    raw = open(path, "rb").read()
    body = zlib.decompress(raw[8:]) if raw[:3] == b"CWS" else raw[8:]
    nbits = body[0] >> 3
    pos = (5 + nbits * 4 + 7) // 8 + 4  # RECT + fps + число кадров
    head, tags = body[:pos], []
    while pos < len(body):
        code_len = struct.unpack_from("<H", body, pos)[0]
        code, length, start = code_len >> 6, code_len & 63, pos + 2
        if length == 63:
            length = struct.unpack_from("<I", body, start)[0]
            start += 4
        tags.append((code, body[pos:start + length], body[start:start + length]))
        pos = start + length
        if code == 0:
            break
    return raw[3], head, tags


def abc_tag(code, data):
    # всегда DoABC с флагом lazy: классы создаются только по обращению
    if code == 82:
        data = data[4:]
    else:
        data = b"\0" + data
    data = struct.pack("<I", 1) + data
    return struct.pack("<HI", (82 << 6) | 63, len(data)) + data


def inject():
    version, head, tags = read_swf(SRC_SWF)
    extra = [abc_tag(c, d) for c, _, d in read_swf(WORK + "/stubs.swf")[2] if c in (72, 82)]
    if not extra:
        sys.exit("в stubs.swf нет DoABC")
    at = next(i for i, t in enumerate(tags) if t[0] in (72, 82))
    body = head + b"".join([t[1] for t in tags[:at]] + extra + [t[1] for t in tags[at:]])
    os.makedirs("out", exist_ok=True)
    with open(OUT_SWF, "wb") as f:
        f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
    print("OK:", OUT_SWF, "вшито блоков:", len(extra), "классов:", len(CLASSES))


usage_report()
make_interfaces()
compile_stubs()
inject()
