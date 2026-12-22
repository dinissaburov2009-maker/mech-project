"""Разбор оригинального APK из релиза с тегом apk. Ничего в игре не меняет."""
import glob
import hashlib
import io
import os
import subprocess
import zipfile

DIR = "/tmp/apk"


def run(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return "ОШИБКА %s: %s" % (cmd[0], e)


def sha(data):
    return hashlib.sha1(data).hexdigest()


print(run("gh", "release", "view", "apk", "--json", "assets", "-q",
          '.assets[] | "\\(.name) \\(.size)"'))
os.makedirs(DIR, exist_ok=True)
print(run("gh", "release", "download", "apk", "-D", DIR, "--clobber"))

tools = sorted(glob.glob(os.environ.get("ANDROID_HOME", "/usr/local/lib/android/sdk") + "/build-tools/*"))
print("build-tools:", tools[-1:] or "нет")
ours = {sha(open(p, "rb").read()): os.path.basename(p) for p in glob.glob("raw_assets/*")}


def inspect(name, data):
    print("=== %s, %d байт, sha1 %s" % (name, len(data), sha(data)))
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        print("не zip/apk")
        return
    for i in z.infolist():
        n = i.filename
        if n.endswith(".apk"):
            inspect(n, z.read(n))
            continue
        if n.startswith("res/"):
            continue
        same = ""
        if n.startswith("assets/"):
            h = sha(z.read(n))
            same = " = raw_assets/" + ours[h] if h in ours else ""
        print("%10d %d %s%s" % (i.file_size, i.compress_type, n, same))
        if n.endswith("application.xml"):
            print(z.read(n).decode("utf-8", "replace"))


for path in sorted(glob.glob(DIR + "/*")):
    inspect(os.path.basename(path), open(path, "rb").read())
    if tools:
        print(run(tools[-1] + "/aapt", "dump", "badging", path))
        print(run(tools[-1] + "/apksigner", "verify", "--print-certs", path))
