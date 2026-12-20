import glob
import math
import os
import re
import shutil
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "sorted", "ui_clean", "v3_extras")
LAYOUT_DIR = os.path.join(ROOT, "sorted", "layouts")
AI_DIR = os.path.join(ROOT, "ai_packs")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(LAYOUT_DIR, exist_ok=True)
os.makedirs(AI_DIR, exist_ok=True)

report = [
    "================================================================================",
    "STAGE 1 EXTRAS REPORT (filters, colorTransform, blend, text params + missing sprites)",
    "NOTE: writes ONLY to sorted/ui_clean/v3_extras, sorted/layouts/stage1_extras_*.txt, ai_packs/*",
    "================================================================================",
    "",
]

# ----------------------------------------------------------------------
# 1. symbols.csv + XML
# ----------------------------------------------------------------------
id_to_class = {}
short_to_id = {}
sym_csv = os.path.join(ROOT, "extracted", "bmmClientCC", "symbolClass", "symbols.csv")
if os.path.isfile(sym_csv):
    with open(sym_csv, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or ";" not in line:
                continue
            cid, cls = line.split(";", 1)
            cid = cid.strip()
            cls = cls.strip()
            if cid.isdigit():
                id_to_class[int(cid)] = cls
                short_to_id[cls.split(".")[-1]] = int(cid)

xml_files = sorted(glob.glob("/tmp/xml_bmm/**/*.xml", recursive=True))
if not xml_files:
    raise RuntimeError("No bmmClientCC XML found")
tags_el = ET.parse(xml_files[0]).getroot().find("tags")
if tags_el is None:
    raise RuntimeError("No <tags> in XML")

sprites = {}
edit_text_els = {}
shape_ids = set()
for el in tags_el:
    t = el.attrib.get("type", "")
    if t == "DefineSpriteTag":
        sid = el.attrib.get("spriteId")
        if sid and sid.isdigit():
            sprites[int(sid)] = el
    elif t == "DefineEditTextTag":
        cid = el.attrib.get("characterID") or el.attrib.get("characterId")
        if cid and cid.isdigit():
            edit_text_els[int(cid)] = el
    elif t.startswith("DefineShape"):
        cid = el.attrib.get("shapeId") or el.attrib.get("characterID") or el.attrib.get("characterId")
        if cid and cid.isdigit():
            shape_ids.add(int(cid))


def resolve(spec):
    if isinstance(spec, int):
        return spec
    if spec in short_to_id:
        return short_to_id[spec]
    keys = sorted(short_to_id.keys())
    for k in keys:
        if k.startswith(spec + "_"):
            return short_to_id[k]
    for k in keys:
        if k.startswith(spec):
            return short_to_id[k]
    return None


def describe_el(el, skip_type=False, depth=0, maxdepth=5):
    attrs = []
    for k, v in el.attrib.items():
        if skip_type and k == "type":
            continue
        attrs.append(k + "=" + str(v))
    s = el.tag + "[" + " ".join(attrs) + "]"
    kids = list(el)
    if kids and depth < maxdepth:
        s += "{" + "; ".join(describe_el(c, False, depth + 1, maxdepth) for c in kids) + "}"
    elif (not kids) and el.text and el.text.strip():
        s += "=" + el.text.strip()[:80]
    return s


def frame_labels(sid):
    sp = sprites.get(sid)
    labels = {}
    if sp is None:
        return labels
    sub = sp.find("subTags")
    if sub is None:
        return labels
    frame = 1
    for ch in sub:
        ct = ch.attrib.get("type", "")
        if ct == "FrameLabelTag":
            nm = ch.attrib.get("name", "").strip()
            if nm:
                labels[frame] = nm
        elif ct == "ShowFrameTag":
            frame += 1
    return labels


# ----------------------------------------------------------------------
# 2. DEEP DUMP WITH FILTERS / COLORTRANSFORM / BLEND / TEXT PARAMS
# ----------------------------------------------------------------------
dump_lines = [
    "================================================================================",
    "STAGE 1 EXTRAS: FULL PlaceObject ATTRIBUTES (filters, colorTransform, blend, clip) + EDIT TEXT PARAMS",
    "Every PlaceObject prints ALL attributes with value != false/empty and ALL children (matrix, colorTransform,",
    "surfaceFilterList...). Frame 1 only for nested sprites; ALL frames for roots marked [ALL FRAMES].",
    "================================================================================",
    "",
]
text_ids_seen = set()


def walk(sid, indent, depth, all_frames, maxdepth):
    sp = sprites.get(sid)
    if sp is None:
        return
    cls = id_to_class.get(sid, "sprite_" + str(sid))
    fc = sp.attrib.get("frameCount", "?")
    dump_lines.append(f"{indent}=== SPRITE {sid}: {cls} | frames={fc} ===")
    sub = sp.find("subTags")
    if sub is None:
        return
    frame = 1
    for ch in sub:
        ct = ch.attrib.get("type", "")
        if ct == "ShowFrameTag":
            frame += 1
            if (not all_frames) and frame > 1:
                break
            continue
        if ct == "FrameLabelTag":
            dump_lines.append(f"{indent}  [FrameLabel f{frame}] \"{ch.attrib.get('name', '')}\"")
            continue
        if ct.startswith("RemoveObject"):
            dump_lines.append(f"{indent}  f{frame} REMOVE depth={ch.attrib.get('depth')}")
            continue
        if ct.startswith("PlaceObject"):
            attrs = []
            for k, v in ch.attrib.items():
                if k == "type" or v in ("false", ""):
                    continue
                attrs.append(k + "=" + str(v))
            kids = []
            for c in ch:
                if c.tag == "clipActions":
                    continue
                kids.append(describe_el(c))
            dump_lines.append(f"{indent}  f{frame} PLACE " + " ".join(attrs) + (" | " + " ; ".join(kids) if kids else ""))
            cid_s = ch.attrib.get("characterId", "")
            if cid_s.isdigit():
                cid = int(cid_s)
                if cid in edit_text_els:
                    text_ids_seen.add(cid)
                if cid in sprites and depth < maxdepth and frame == 1:
                    walk(cid, indent + "    ", depth + 1, False, maxdepth)


root_specs = [
    # (spec, all_frames, maxdepth)
    ("BMScreenBattle", False, 2),
    ("BMScreenBattleInterfaceTop", False, 4),
    ("BMScreenBattleInterfaceBottom", False, 4),
    ("BMScreenBattleOptions", False, 3),
    ("BMScreenConfirmation", False, 3),
    ("BMMechBattleTooltip", False, 3),
    ("BMBar", False, 3),
    ("BMBar_small", False, 3),
    ("mcBarFill_19", True, 2),
    ("BMButton", False, 3),
    ("mcButtonRegularBackgrounds_37", True, 2),
    ("BMButtonBattle", False, 3),
    ("BMButton_pictureC", False, 3),
    ("BMButton_pictureD", False, 3),
    ("BMButton_pictureE", False, 3),
    ("BMButton_pictureI", False, 3),
    ("BMAutoplayAndGameSpeedPanel2", False, 3),
    ("BMGameX1SpeedButton", True, 2),
    ("BMGameX2SpeedButton", True, 2),
    ("BMUserAutopilotOnButton", True, 2),
    ("BMUserAutopilotOffButton", True, 2),
    ("mcOverheat", True, 2),
    ("mcActionErrorMessageBackground", True, 2),
    ("mcTurnOwnerMessageBackground", True, 2),
    ("mcFinishMove", True, 2),
    ("mcBattleAnnouncer", True, 3),
    ("mcClockAlertAnim", True, 2),
    ("mcChatAlert", True, 2),
    ("mcActionPoint", True, 2),
    ("screenBattleInterfaceTop_resistanceFlag", True, 2),
    ("mcMechTurnMarker1", True, 2),
    ("mcMechTurnMarker2", True, 2),
    ("mcMapBorder", True, 2),
    ("mcStepNumberLine", True, 2),
    ("mcActionRange", True, 2),
    ("mcClock", True, 2),
    (3736, False, 3),
    (3737, False, 3),
    (3720, False, 3),
    (3718, False, 3),
    (3745, False, 3),
    (3747, False, 2),
]
for spec, allf, md in root_specs:
    sid = resolve(spec)
    if sid is None or sid not in sprites:
        dump_lines.append(f"[NOT A SPRITE / NOT FOUND] {spec} -> {sid}")
        report.append(f"[WARN] dump root not found as sprite: {spec} -> {sid}")
        dump_lines.append("")
        continue
    dump_lines.append(f"##### ROOT {spec} (sid={sid}) {'[ALL FRAMES]' if allf else '[frame 1]'} #####")
    walk(sid, "", 1, allf, md)
    dump_lines.append("")

dump_lines.append("================================================================================")
dump_lines.append("EDIT TEXT PARAMS (all attributes + children; initialText cut at 900 chars)")
dump_lines.append("================================================================================")
for cid in sorted(text_ids_seen):
    el = edit_text_els[cid]
    attrs = []
    for k, v in el.attrib.items():
        if k == "type" or v in ("false", ""):
            continue
        sv = str(v)
        if len(sv) > 900:
            sv = sv[:900] + "..."
        attrs.append(k + "=" + sv)
    kids = "; ".join(describe_el(c) for c in el)
    init = el.attrib.get("initialText", "")
    hints = []
    for key in ("letterspacing", "leading", "kerning", "size", "color", "face"):
        m = re.findall(key + r'="([^"]*)"', init, flags=re.IGNORECASE)
        if m:
            hints.append(key + "=" + ",".join(sorted(set(m))))
    if "<b>" in init.lower():
        hints.append("bold")
    dump_lines.append(f"TEXT cid={cid} " + " ".join(attrs) + (" | " + kids if kids else "") + (" | HINTS: " + " ".join(hints) if hints else ""))

dump_txt = "\n".join(dump_lines)
for d in (LAYOUT_DIR, AI_DIR):
    with open(os.path.join(d, "stage1_extras_filters_text.txt"), "w", encoding="utf-8") as f:
        f.write(dump_txt)
report.append(f"[OK] stage1_extras_filters_text.txt: {len(dump_txt.encode('utf-8'))} bytes, edit texts described: {len(text_ids_seen)}")

# summary: which filter types / colorTransform / blend are used anywhere in dump
filter_hits = sorted(set(re.findall(r"type=([A-Z]+FILTER)", dump_txt)))
report.append("[INFO] filter types found in dumped sprites: " + (", ".join(filter_hits) if filter_hits else "NONE (no surfaceFilterList items found)"))
report.append("[INFO] PLACE lines with colorTransform: " + str(len(re.findall(r"colorTransform\[", dump_txt))))
report.append("[INFO] PLACE lines with filters: " + str(len(re.findall(r"surfaceFilterList", dump_txt))))
report.append("[INFO] PLACE lines with blendMode: " + str(len(re.findall(r" blendMode=", dump_txt))))


# ----------------------------------------------------------------------
# 3. EXPORT MISSING / RAW SPRITES & SHAPES AS PNG
# ----------------------------------------------------------------------
def find_sprite_dir(sid):
    for pat in ("/tmp/bmm_sprites/DefineSprite_" + str(sid), "/tmp/bmm_sprites/DefineSprite_" + str(sid) + "_*"):
        for m in sorted(glob.glob(pat)):
            if os.path.isdir(m):
                return m
    return None


def list_pngs_num(folder):
    if not folder or not os.path.isdir(folder):
        return []
    pngs = [fn for fn in os.listdir(folder) if fn.lower().endswith(".png")]

    def nk(n):
        d = "".join(c for c in os.path.splitext(n)[0] if c.isdigit())
        return (int(d) if d else 10 ** 9, n)

    return [os.path.join(folder, fn) for fn in sorted(pngs, key=nk)]


def find_shape_png(cid):
    cands = glob.glob("/tmp/bmm_shapes/**/" + str(cid) + ".png", recursive=True)
    cands += glob.glob("/tmp/bmm_shapes/**/shape_" + str(cid) + "*.png", recursive=True)
    cands += glob.glob("/tmp/bmm_shapes/**/DefineShape*_" + str(cid) + ".png", recursive=True)
    return sorted(cands)


def safe_label(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", s).strip("_")


export_specs = [
    ("battle_overheat_glow", "mcOverheat"),
    ("battle_action_error_bg", "mcActionErrorMessageBackground"),
    ("battle_turn_owner_bg", "mcTurnOwnerMessageBackground"),
    ("battle_clock_alert_anim", "mcClockAlertAnim"),
    ("battle_chat_alert", "mcChatAlert"),
    ("battle_resist_flag_all", "screenBattleInterfaceTop_resistanceFlag"),
    ("battle_banner_image", 3797),
    ("battle_banner_image_sub", 3796),
    ("battle_top_unnamed_3747", 3747),
    ("battle_top_unnamed_3718", 3718),
    ("battle_clock_body_3745", 3745),
    ("battle_clock_full", "mcClock"),
    ("bar_background_380", 380),
    ("bar_gloss_big_388", 388),
    ("bar_gloss_small_1856", 1856),
    ("bar_frame2_1025", 1025),
    ("bar_shape_379", 379),
    ("btn_picture_over_5330", 5330),
    ("btn_picture_selected_5332", 5332),
    ("btn_picture_disabled_5334", 5334),
    ("btn_regular_over_5364", 5364),
    ("btn_regular_selected_5366", 5366),
    ("btn_regular_disabled_5304", 5304),
    ("btn_battle_over_5267", 5267),
    ("btn_battle_blocked_5284", 5284),
    ("btn_battle_bg_down_5281", 5281),
    ("btn_battle_bg_up_5280", 5280),
    ("autoplay_arrow_933", 933),
    ("info_text_box_3812", 3812),
    ("mech_turn_marker1", "mcMechTurnMarker1"),
    ("mech_turn_marker2", "mcMechTurnMarker2"),
    ("map_border", "mcMapBorder"),
    ("step_number_line", "mcStepNumberLine"),
]
sheet_items = []
for name, spec in export_specs:
    cid = resolve(spec)
    if cid is None:
        report.append(f"[MISSING] {name}: no symbol/id for {spec}")
        continue
    dst_dir = os.path.join(OUT_DIR, name)
    sdir = find_sprite_dir(cid)
    pngs = list_pngs_num(sdir)
    source = "sprite"
    if not pngs:
        pngs = find_shape_png(cid)
        source = "shape"
    if not pngs:
        report.append(f"[MISSING] {name}: id={cid} class={id_to_class.get(cid, '?')} - no PNG exported (neither sprite nor shape)")
        continue
    os.makedirs(dst_dir, exist_ok=True)
    labels = frame_labels(cid)
    first = None
    for idx, fp in enumerate(pngs, start=1):
        lbl = labels.get(idx, "")
        fname = (f"{idx:02d}_{safe_label(lbl)}.png" if lbl else f"{idx:02d}.png")
        dst = os.path.join(dst_dir, fname)
        shutil.copy2(fp, dst)
        if first is None:
            first = dst
    with Image.open(first) as im:
        w, h = im.size
    report.append(f"[OK] {name}: id={cid} class={id_to_class.get(cid, '?')} src={source} frames={len(pngs)} first={w}x{h} labels={labels if labels else '-'}")
    sheet_items.append((name, first))

# ----------------------------------------------------------------------
# 4. CONTACT SHEET
# ----------------------------------------------------------------------
RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS
FONT = ImageFont.load_default()


def make_sheet(items, out_fp, title, cols=6, cell_w=230, cell_h=155):
    if not items:
        return
    pad = 12
    header_h = 34
    label_h = 28
    rows = math.ceil(len(items) / cols)
    sheet_w = pad + cols * (cell_w + pad)
    sheet_h = header_h + pad + rows * (cell_h + pad)
    sheet = Image.new("RGBA", (sheet_w, sheet_h), (18, 20, 26, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 10), f"{title} | count={len(items)}", fill=(240, 200, 90, 255), font=FONT)
    tbox_w = cell_w - 8
    tbox_h = cell_h - label_h - 8
    for idx, (label, fp) in enumerate(items):
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell_w + pad)
        y = header_h + pad + r * (cell_h + pad)
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], outline=(72, 82, 98, 255), fill=(40, 44, 54, 255))
        dim_str = "err"
        try:
            with Image.open(fp) as im:
                im = im.convert("RGBA")
                ow, oh = im.size
                dim_str = f"{ow}x{oh}"
                scale = min(tbox_w / max(1, ow), tbox_h / max(1, oh), 4.0)
                nw = max(1, int(round(ow * scale)))
                nh = max(1, int(round(oh * scale)))
                im = im.resize((nw, nh), RESAMPLE)
                px = x + 4 + (tbox_w - nw) // 2
                py = y + 4 + (tbox_h - nh) // 2
                sheet.paste(im, (px, py), im)
        except Exception:
            pass
        ty = y + 4 + tbox_h + 4
        lbl = label if len(label) <= 32 else label[:29] + "..."
        draw.text((x + 6, ty), lbl, fill=(235, 240, 250, 255), font=FONT)
        draw.text((x + 6, ty + 12), dim_str, fill=(145, 195, 255, 255), font=FONT)
    sheet.save(out_fp, "PNG", optimize=True)


make_sheet(sheet_items, os.path.join(AI_DIR, "sheet_08_stage1_extras.png"), "SHEET 08: STAGE 1 EXTRAS (first frame of each)")

rep_txt = "\n".join(report)
with open(os.path.join(AI_DIR, "stage1_extras_report.txt"), "w", encoding="utf-8") as f:
    f.write(rep_txt)
with open(os.path.join(OUT_DIR, "extract_report.txt"), "w", encoding="utf-8") as f:
    f.write(rep_txt)
print(rep_txt)
