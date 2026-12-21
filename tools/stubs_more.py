#!/usr/bin/env python3
"""Дополняет build_patched.py и запускает сборку:
автозаглушки для всех классов distriqt/kin по исходникам, файловая система AIR, Device и SoftKeyboard."""
import os, re

MARK = "usage_report()\nmake_interfaces()\ncompile_stubs()\ninject()"
src = open("tools/build_patched.py", encoding="utf-8").read()
exec(src.split(MARK)[0])


def auto_stubs():
    """Для каждого импортируемого, но не заданного класса: константы и методы берём из исходников."""
    users = {}
    for root, _, files in os.walk(SCRIPTS):
        for f in files:
            if f.endswith(".as"):
                text = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
                for full in re.findall(r"import ((?:com\.distriqt|org\.kin)\.[\w.]+);", text):
                    users.setdefault(full, []).append(text)
    for full, texts in sorted(users.items()):
        if full in CLASSES:
            continue
        name = full.rpartition(".")[2]
        text = "\n".join(texts)
        body = consts(**{c: c for c in sorted(set(re.findall(r"\b%s\.([A-Z][A-Z0-9_]+)\b" % name, text)))})
        if name.endswith("Event"):
            body += "public function %s(t:String='',b:Boolean=false,c:Boolean=false){super(t,b,c);}" % name
            cls(full, body, "Event", ["flash.events.Event"], True)
            continue
        methods = set(re.findall(r"\b%s\.(?:service|instance)\.(\w+)\s*\(" % name, text))
        methods -= {"addEventListener", "removeEventListener", "dispatchEvent", "hasEventListener"}
        setup = "".join("s.%s=Svc.%s;" % (m, "no" if m.startswith(("is", "has")) else "noop")
                        for m in sorted(methods))
        body += ("private static var s:Svc;\n"
                 "public static const isSupported:Boolean=false;\n"
                 "public static function init(...a):void{}\n"
                 "public static function get service():Svc{if(!s){s=new Svc();%s}return s;}\n"
                 "public static function get instance():Svc{return service;}\n" % setup)
        body += "public function %s(...a){}\n" % name
        if name.endswith("Builder"):
            chain = set(re.findall(r"\.((?:set|enable)\w+|build)\s*\(", text))
            body += "".join("public function %s(...a):*{return this;}\n" % m for m in sorted(chain))
        cls(full, body, "EventDispatcher", SI, True)
        print("автозаглушка", full)


def device_and_keyboard():
    app = DQ + "application.Application"
    strings = ["brand", "device", "manufacturer", "model", "name", "product"]
    CLASSES[DQ + "application.Device"] = (
        "package com.distriqt.extension.application {\npublic interface Device {\n%s"
        "function get yearClass():int;\n}\n}\n" % "".join("function get %s():String;\n" % m for m in strings))
    CLASSES["stubs.ImplDevice"] = (
        "package stubs {\nimport com.distriqt.extension.application.Device;\n"
        "public class ImplDevice implements Device {\n%s"
        "public function get yearClass():int{return 2018;}\n}\n}\n"
        % "".join("public function get %s():String{return 'web';}\n" % m for m in strings))
    kb = DQ + "application.keyboard.SoftKeyboard"
    CLASSES[kb] = (
        "package com.distriqt.extension.application.keyboard {\nimport flash.events.IEventDispatcher;\n"
        "public interface SoftKeyboard extends IEventDispatcher {\n"
        "function init(...a):*;\nfunction get y():Number;\n}\n}\n")
    CLASSES["stubs.ImplSoftKeyboard"] = (
        "package stubs {\nimport flash.events.EventDispatcher;\nimport %s;\n"
        "public class ImplSoftKeyboard extends EventDispatcher implements SoftKeyboard {\n"
        "public function init(...a):*{return null;}\npublic function get y():Number{return 0;}\n}\n}\n" % kb)
    CLASSES[app] = CLASSES[app].replace(
        "s.setStage=Svc.noop;", "s.setStage=Svc.noop;s.device=new stubs.ImplDevice();")


def filesystem():
    """Файлов на диске нет: exists всегда false, запись ничего не делает."""
    cls("flash.filesystem.File",
        "".join("public static function get %s():File{return new File();}\n" % d for d in (
            "applicationStorageDirectory", "applicationDirectory", "documentsDirectory", "cacheDirectory")) +
        "public var url:String='';public var nativePath:String='';\n"
        "public var exists:Boolean=false;public var isDirectory:Boolean=false;\n"
        "public function File(p:String=null){if(p){url=p;nativePath=p;}}\n"
        "public function resolvePath(p:String):File{return new File(url+'/'+p);}\n"
        "public function getDirectoryListing():Array{return [];}\n" +
        "".join("public function %s(...a):void{}\n" % m for m in (
            "createDirectory", "deleteFile", "deleteDirectory", "copyTo", "moveTo", "load")),
        "EventDispatcher", ED, True)
    cls("flash.filesystem.FileMode",
        consts(READ="read", WRITE="write", APPEND="append", UPDATE="update"))
    cls("flash.filesystem.FileStream",
        "public var bytesAvailable:uint=0;\n" +
        "".join("public function %s(...a):void{}\n" % m for m in (
            "open", "openAsync", "close", "readBytes", "writeBytes", "writeUTFBytes", "writeObject")) +
        "public function readUTFBytes(...a):String{return '';}\n"
        "public function readObject():*{return null;}", "EventDispatcher", ED, True)


usage_report()
make_interfaces()
device_and_keyboard()
filesystem()
auto_stubs()
compile_stubs()
inject()
