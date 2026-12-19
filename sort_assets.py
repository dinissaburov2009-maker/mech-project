#!/usr/bin/env python3
"""
Sort extracted Flash SWF assets into clean game folders compatible with js/assets.js:
  sorted/backgrounds/   - arena backgrounds, floors & mcMechShadow (PNG)
  sorted/ui/            - named UI buttons, HUD, icons, menu screens & skins (PNG)
  sorted/effects/       - battle animation effects & decals (PNG)
  sorted/menu_parts/    - ALL unnamed sprites & raw raster images from bmmClientCC/assets
  sorted/audio/music/   - background music (MP3)
  sorted/audio/sfx/     - sound effects (MP3)
  sorted/items/other/   - harpoon, jet, mission avatars (preserves sorted/items/* & sorted/catalog.json)
"""
import os
import csv
import shutil
import json
import re

EXTRACTED = "extracted"
SORTED = "sorted"

UI_SWFS = [
    "generalLibrary",
    "generalLibraryExt",
    "itemsLibrary1",
    "itemsLibrary2",
    "assets",
    "bmmClientCC",
]
MENU_EXTRA_SWFS = ("bmmClientCC", "assets")
SKIP_UI_PREFIXES = ("mx.", "fl.", "flash.", "org.", "com.", "away3d.")

EFFECT_PREFIXES = (
    "defaultDamageDecal",
    "effect_",
    "Grp_energyCharge_",
    "bullet",
    "flame",
    "grenade",
    "heat",
    "laser",
    "machineGunFire",
    "orb",
    "repair",
    "rocket",
    "shockWave",
    "shotgunFire",
    "skullFire",
    "snow_bullet",
    "stomp",
    "teleport",
    "electricity",
    "debrie_",
    "explosion_",
    "smallExplosion",
    "grpBeam",
    "chargeEngineAnimation",
    "mcBulletShell",
    "glowOrange",
    "jumpJetAnim",
    "shutDownAnim",
)
EFFECT_EXACT = {
    "chicken",
    "energyExplosion",
    "megaExplosion",
    "megaExplosionFalloutOnly",
    "orbExplosion",
}


def reset_dir(path):
    if os.path.exists(path):
        shutil.rmtree(path)
    os.makedirs(path, exist_ok=True)


def find_subdir(swf_name, candidates):
    for cand in candidates:
        p = os.path.join(EXTRACTED, swf_name, cand)
        if os.path.isdir(p):
            return p
    return None


def read_symbols(swf_name):
    csv_path = os.path.join(EXTRACTED, swf_name, "symbolClass", "symbols.csv")
    symbols = {}
    if not os.path.exists(csv_path):
        return symbols
    with open(csv_path, encoding="utf-8-sig", errors="ignore") as f:
        for row in csv.reader(f, delimiter=";"):
            if len(row) >= 2 and row[0].strip().isdigit():
                symbols[int(row[0].strip())] = row[1].strip()
    return symbols


def sanitize(name):
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)


def index_sprite_dirs(sprites_dir):
    dir_by_id = {}
    for d in os.listdir(sprites_dir):
        m = re.match(r"DefineSprite_(\d+)", d)
        if m:
            dir_by_id[int(m.group(1))] = os.path.join(sprites_dir, d)
    return dir_by_id


def sorted_png_paths(folder):
    names = sorted(
        [f for f in os.listdir(folder) if f.lower().endswith(".png")],
        key=lambda x: int(re.sub(r"\D", "", x) or 0),
    )
    return [os.path.join(folder, f) for f in names]


def load_existing_json(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def classify_symbol(swf_name, short_name, prev_catalog):
    if swf_name == "backgrounds":
        return "backgrounds"
    if swf_name == "effects":
        return "effects"

    prev = prev_catalog.get(short_name)
    if isinstance(prev, dict) and prev.get("category") in ("backgrounds", "effects", "ui"):
        return prev["category"]

    if short_name == "mcMechShadow" or short_name.startswith(("Grp_background_", "Grp_floor_")):
        return "backgrounds"

    if short_name in EFFECT_EXACT or short_name.startswith(EFFECT_PREFIXES):
        return "effects"

    return "ui"


def add_sprite_entry(catalog, swf_name, clean_name, category, pngs):
    if clean_name in catalog:
        return False

    out_base = os.path.join(SORTED, category)
    os.makedirs(out_base, exist_ok=True)

    if len(pngs) == 1:
        dst = os.path.join(out_base, f"{clean_name}.png")
        shutil.copy2(pngs[0], dst)
        files = [f"sorted/{category}/{clean_name}.png"]
    else:
        dst_dir = os.path.join(out_base, clean_name)
        os.makedirs(dst_dir, exist_ok=True)
        files = []
        for idx, src_png in enumerate(pngs, 1):
            shutil.copy2(src_png, os.path.join(dst_dir, f"{idx}.png"))
            files.append(f"sorted/{category}/{clean_name}/{idx}.png")

    catalog[clean_name] = {
        "category": category,
        "source": swf_name,
        "frames": len(pngs),
        "files": files,
    }
    return True


def collect_swf_sprites(swf_name, catalog, prev_catalog, forced_category=None):
    sprites_dir = find_subdir(swf_name, ("sprite", "sprites"))
    used_ids = set()
    if not sprites_dir:
        print(f"[skip] {swf_name}: sprite folder not found")
        return used_ids

    symbols = read_symbols(swf_name)
    dir_by_id = index_sprite_dirs(sprites_dir)

    for sid, sym_name in symbols.items():
        if sym_name.startswith(SKIP_UI_PREFIXES) and not sym_name.startswith("com.supermechs."):
            continue
        sdir = dir_by_id.get(sid)
        if not sdir:
            continue

        pngs = sorted_png_paths(sdir)
        if not pngs:
            continue

        short = sym_name.rsplit(".", 1)[-1]
        clean = sanitize(short)
        category = forced_category or classify_symbol(swf_name, clean, prev_catalog)

        if add_sprite_entry(catalog, swf_name, clean, category, pngs):
            used_ids.add(sid)

        if swf_name == "generalLibraryExt" and clean.startswith("mcMechTurnMarker"):
            prefixed = f"generalLibraryExt_{clean}"
            add_sprite_entry(catalog, swf_name, prefixed, category, pngs)

    return used_ids


def collect_menu_extra_parts(swf_name, used_ids, extra_catalog):
    sprites_out = os.path.join(SORTED, "menu_parts", "sprites")
    images_out = os.path.join(SORTED, "menu_parts", "images")
    os.makedirs(sprites_out, exist_ok=True)
    os.makedirs(images_out, exist_ok=True)

    sprites_dir = find_subdir(swf_name, ("sprite", "sprites"))
    if sprites_dir:
        dir_by_id = index_sprite_dirs(sprites_dir)
        for sid in sorted(dir_by_id.keys()):
            if sid in used_ids:
                continue
            sdir = dir_by_id[sid]
            pngs = sorted_png_paths(sdir)
            if not pngs:
                continue
            key = f"{swf_name}_sprite_{sid}"
            if len(pngs) == 1:
                dst = os.path.join(sprites_out, f"{key}.png")
                shutil.copy2(pngs[0], dst)
                files = [f"sorted/menu_parts/sprites/{key}.png"]
            else:
                dst_dir = os.path.join(sprites_out, key)
                os.makedirs(dst_dir, exist_ok=True)
                files = []
                for idx, src_png in enumerate(pngs, 1):
                    shutil.copy2(src_png, os.path.join(dst_dir, f"{idx}.png"))
                    files.append(f"sorted/menu_parts/sprites/{key}/{idx}.png")
            extra_catalog["sprites"][key] = {
                "source": swf_name,
                "id": sid,
                "frames": len(pngs),
                "files": files,
            }

    img_dir = find_subdir(swf_name, ("image", "images"))
    if img_dir:
        for fname in sorted(os.listdir(img_dir)):
            src = os.path.join(img_dir, fname)
            if not os.path.isfile(src):
                continue
            ext = os.path.splitext(fname)[1].lower()
            if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
                continue
            clean_fname = sanitize(f"{swf_name}_{fname}")
            dst = os.path.join(images_out, clean_fname)
            shutil.copy2(src, dst)
            extra_catalog["images"][clean_fname] = {
                "source": swf_name,
                "file": f"sorted/menu_parts/images/{clean_fname}",
            }


def sort_audio(swf_name, subcat):
    snd_dir = find_subdir(swf_name, ("sound", "sounds"))
    if not snd_dir:
        print(f"[skip] {swf_name}: sound folder not found")
        return []

    out_dir = os.path.join(SORTED, "audio", subcat)
    reset_dir(out_dir)

    symbols = read_symbols(swf_name)
    file_by_id = {}
    for f in os.listdir(snd_dir):
        m = re.match(r"(\d+)", f)
        if m:
            file_by_id[int(m.group(1))] = f

    copied = []
    used = set()
    for sid, sym_name in symbols.items():
        src_file = file_by_id.get(sid)
        if not src_file:
            continue
        ext = os.path.splitext(src_file)[1].lower()
        short = sanitize(sym_name.rsplit(".", 1)[-1])
        dst_name = f"{short}{ext}"
        if dst_name in used:
            dst_name = f"{short}_{sid}{ext}"
        used.add(dst_name)
        shutil.copy2(os.path.join(snd_dir, src_file), os.path.join(out_dir, dst_name))
        copied.append(dst_name)
    return copied


def sort_items_other(existing_swf_catalog):
    out_dir = os.path.join(SORTED, "items", "other")
    os.makedirs(out_dir, exist_ok=True)
    count = 0

    for swf in ("itemsLibrary1", "itemsLibrary2", "generalLibrary"):
        sprites_dir = find_subdir(swf, ("sprite", "sprites"))
        if not sprites_dir:
            continue
        symbols = read_symbols(swf)
        dir_by_id = index_sprite_dirs(sprites_dir)

        for sid, sym in symbols.items():
            short = sym.rsplit(".", 1)[-1]
            low = short.lower()
            if any(k in low for k in ("missionavatar", "jeep", "tank", "harpoon", "jet")):
                sdir = dir_by_id.get(sid)
                if not sdir:
                    continue
                pngs = sorted_png_paths(sdir)
                if not pngs:
                    continue
                clean = sanitize(short)
                dst_rel = f"sorted/items/other/{clean}.png"
                shutil.copy2(pngs[0], os.path.join(out_dir, f"{clean}.png"))
                if clean not in existing_swf_catalog:
                    src_rel = pngs[0].replace("\\", "/")
                    existing_swf_catalog[clean] = {
                        "category": "other",
                        "img": dst_rel,
                        "frames": 1,
                        "src": src_rel,
                    }
                count += 1
    return count


def main():
    os.makedirs(SORTED, exist_ok=True)

    ui_catalog_path = os.path.join(SORTED, "ui_catalog.json")
    prev_ui_catalog = load_existing_json(ui_catalog_path)

    swf_catalog_path = os.path.join(SORTED, "catalog.json")
    swf_catalog = load_existing_json(swf_catalog_path)

    if find_subdir("backgrounds", ("sprite", "sprites")) or find_subdir("generalLibrary", ("sprite", "sprites")):
        reset_dir(os.path.join(SORTED, "backgrounds"))
    if find_subdir("effects", ("sprite", "sprites")) or find_subdir("generalLibrary", ("sprite", "sprites")):
        reset_dir(os.path.join(SORTED, "effects"))
    reset_dir(os.path.join(SORTED, "ui"))
    reset_dir(os.path.join(SORTED, "menu_parts"))

    ui_catalog = {}
    collect_swf_sprites("backgrounds", ui_catalog, prev_ui_catalog, forced_category="backgrounds")
    collect_swf_sprites("effects", ui_catalog, prev_ui_catalog, forced_category="effects")

    used_by_swf = {}
    for swf in UI_SWFS:
        used_by_swf[swf] = collect_swf_sprites(swf, ui_catalog, prev_ui_catalog)

    extra_catalog = {"sprites": {}, "images": {}}
    for swf in MENU_EXTRA_SWFS:
        collect_menu_extra_parts(swf, used_by_swf.get(swf, set()), extra_catalog)

    music = sort_audio("music", "music")
    sfx = sort_audio("sounds", "sfx")
    other_cnt = sort_items_other(swf_catalog)

    with open(ui_catalog_path, "w", encoding="utf-8") as f:
        json.dump(ui_catalog, f, indent=2, ensure_ascii=False)

    with open(os.path.join(SORTED, "menu_parts_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(extra_catalog, f, indent=2, ensure_ascii=False)

    with open(swf_catalog_path, "w", encoding="utf-8") as f:
        json.dump(swf_catalog, f, indent=2, ensure_ascii=False)

    counts = {
        "backgrounds": sum(1 for v in ui_catalog.values() if v.get("category") == "backgrounds"),
        "effects": sum(1 for v in ui_catalog.values() if v.get("category") == "effects"),
        "ui": sum(1 for v in ui_catalog.values() if v.get("category") == "ui"),
        "menu_extra_sprites": len(extra_catalog["sprites"]),
        "menu_extra_images": len(extra_catalog["images"]),
        "music": len(music),
        "sfx": len(sfx),
        "items_other": other_cnt,
    }
    print("SORT COMPLETE:", json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
