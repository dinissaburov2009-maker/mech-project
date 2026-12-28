"""Generate a non-activatable visual target catalog from public raid observations.

No game/runtime IDs, inferred item classes, unit cloning or activation. A multi-cell
group describes observations, not guaranteed per-cell or per-slot inventories.
Only repeated records of the same identity with compatible observed HUDs are
corroborated. Any incompatible repeat fails the entire generation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path


class EvidenceError(ValueError):
    """Invalid or contradictory public evidence."""


def require(condition, detail):
    if not condition:
        raise EvidenceError(detail)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def integer(value, label, low=0, high=None):
    require(type(value) is int and value >= low and (high is None or value <= high), f"{label}: invalid integer {value!r}")
    return value


def time_value(value, label, duration):
    require(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= duration,
            f"{label}: invalid source timestamp {value!r}")
    return value


def nonempty_string(value, label):
    require(isinstance(value, str) and bool(value.strip()), f"{label}: missing text")
    return value


def cell_list(value, label, limit, nonempty=False):
    require(isinstance(value, list) and (value or not nonempty), f"{label}: missing cells")
    cells = [integer(x, label, 1, limit) for x in value]
    require(len(cells) == len(set(cells)), f"{label}: duplicate cells")
    return sorted(cells)


def sample_of(value, duration, label):
    require(isinstance(value, dict), f"{label}: invalid HUD")
    require({"hp","energy","heat","resistance_e_h_p","seconds"} <= value.keys(), f"{label}: missing HUD field")
    resistance = value["resistance_e_h_p"]
    if resistance is not None:
        require(isinstance(resistance, list) and len(resistance) == 3, f"{label}: invalid resistance triple")
        # Signed values are legal evidence; null stands for unread field.
        require(all(type(x) is int or x is None for x in resistance), f"{label}: invalid resistance value")
    return {"hp":integer(value["hp"], label+" HP",1),
            "energy":integer(value["energy"], label+" energy"),
            "heat":integer(value["heat"], label+" heat"),
            "resistance_e_h_p":resistance,
            "seconds":time_value(value["seconds"], label, duration)}


def normalize_record(record, sources, dataset):
    require(isinstance(record, dict), f"{dataset}: invalid record")
    rid=nonempty_string(record.get("id"), f"{dataset} record ID")
    key=(integer(record.get("round"),rid+" round",1),
         integer(record.get("tier"),rid+" tier",1,6),
         integer(record.get("team"),rid+" team",1,3))
    source=record.get("source")
    require(isinstance(source,str) and source in sources, f"{rid}: unknown source")
    src=sources[source]
    require(isinstance(src,dict), f"{rid}: invalid source metadata")
    url=nonempty_string(src.get("url"),rid+" source URL")
    require(url.startswith("https://www.youtube.com/watch?v="), f"{rid}: non-public/unsupported source")
    duration=src.get("duration_seconds")
    require(type(duration) in (int,float) and math.isfinite(duration) and duration>0, f"{rid}: invalid duration")
    year=integer(src.get("year"),rid+" source year",1900)
    theme=nonempty_string(record.get("theme_visual"),rid+" visual theme")
    times=record.get("map_observation_seconds")
    require(isinstance(times,list) and bool(times), f"{rid}: missing map evidence")
    times=[time_value(t,rid+" map",duration) for t in times]
    grid=record.get("grid")
    require(isinstance(grid,dict), f"{rid}: missing grid")
    r=integer(grid.get("rows"),rid+" rows",1,100)
    c=integer(grid.get("columns"),rid+" columns",1,100)
    start=integer(grid.get("start"),rid+" start",1,r*c)
    ordinary=cell_list(grid.get("ordinary_block_visual_cells"),rid+" blocks",r*c)
    walls=cell_list(grid.get("gate_wall_inferred_cells"),rid+" inferred gate walls",r*c)
    occupied=[start]+ordinary+walls
    groups=grid.get("groups")
    require(isinstance(groups,list) and bool(groups),f"{rid}: no groups")
    normalized=[]
    for ix,group in enumerate(groups):
        label=f"{rid} group {ix+1}"
        require(isinstance(group,dict),f"{label}: invalid group")
        family=nonempty_string(group.get("visual_family"),label+" family")
        cells=cell_list(group.get("cells"),label+" cells",r*c,True)
        occupied.extend(cells)
        samples=group.get("observed_unit_hud")
        require(isinstance(samples,list) and bool(samples),f"{label}: missing HUD samples")
        samples=[sample_of(s,duration,label) for s in samples]
        require(len({s["seconds"] for s in samples})==len(samples), f"{label}: duplicate or contradictory same-time HUD")
        require(len(samples)<=len(cells)*key[2],f"{label}: too many samples for group slots; needs explicit review")
        samples.sort(key=lambda s:s["seconds"])
        normalized.append({"visual_family":family,"cells":cells,"hud_samples":samples,"notes":group.get("notes")})
    require(len(occupied)==len(set(occupied)), f"{rid}: overlapping start/block/wall/enemy cells")
    normalized.sort(key=lambda g:g["cells"])
    geometry={"rows":r,"columns":c,"start":start,"ordinary_block_visual_cells":ordinary,
              "gate_wall_inferred_cells":walls,"enemy_occupied_cells":sorted(x for g in normalized for x in g["cells"])}
    provenance={"dataset":dataset,"record_id":rid,"source_key":source,"source_url":url,"source_year":year,
                "map_observation_seconds":sorted(times)}
    return {"identity":{"round":key[0],"tier":key[1],"team":key[2]},"theme_visual":theme,
            "geometry":geometry,"provenance":provenance,"groups":normalized,
            "record_notes":record.get("notes")}


def hud_value(sample):
    return {k:sample[k] for k in ("hp","energy","heat","resistance_e_h_p")}


def compatible(a,b):
    if any(a[field]!=b[field] for field in ("hp","energy","heat")):
        return False
    ar,br=a["resistance_e_h_p"],b["resistance_e_h_p"]
    return ar is None or br is None or all(x is None or y is None or x==y for x,y in zip(ar,br))


def compare_repeats(a,b):
    """Prove compatible evidence without using visual-label aliases or cloning."""
    aid,bid=a["provenance"]["record_id"],b["provenance"]["record_id"]
    label=f"{aid} vs {bid}"
    require(a["identity"]==b["identity"],f"{label}: unrelated identity")
    require(a["geometry"]==b["geometry"] and a["theme_visual"]==b["theme_visual"],
            f"{label}: repeated identity has contradictory map/theme")
    team=a["identity"]["team"]
    ac={c:g for g in a["groups"] for c in g["cells"]}
    bc={c:g for g in b["groups"] for c in g["cells"]}
    matches=[]
    for cell in ac:
        ga,gb=ac[cell],bc[cell]
        sa,sb=ga["hud_samples"],gb["hud_samples"]
        if ga["cells"]==gb["cells"]:
            require(len(sa)==len(sb),f"{label}: incomplete comparable sample series for cell {cell}")
            pairs=list(zip(sa,sb))
        else:
            # Only a one-sample solo aggregate can corroborate refined solo
            # cells. Source aggregate remains an aggregate, never cloned.
            require(team==1 and len(sa)==len(sb)==1 and
                    (set(ga["cells"])<=set(gb["cells"]) or set(gb["cells"])<=set(ga["cells"])),
                    f"{label}: ambiguous group refinement for cell {cell}")
            pairs=[(sa[0],sb[0])]
        require(all(compatible(x,y) for x,y in pairs),f"{label}: contradictory HUD evidence at cell {cell}")
        matches.append({"cell":cell,"a_group_cells":ga["cells"],"b_group_cells":gb["cells"],
                        "samples":[{"a_seconds":x["seconds"],"b_seconds":y["seconds"],
                                    "exact_hud_match":hud_value(x)==hud_value(y)}
                                   for x,y in pairs]})
    return {"record_a":aid,"record_b":bid,"cell_checks":sorted(matches,key=lambda m:m["cell"])}


def targets_for(observation):
    team=observation["identity"]["team"]
    result=[]
    for group in observation["groups"]:
        samples=group["hud_samples"]
        expected=team*len(group["cells"])
        complete=len(samples)==expected
        result.append({"cells":group["cells"],"visual_family":group["visual_family"],
                       "expected_unit_slots":expected,"sample_count":len(samples),
                       "count_complete":complete,
                       "all_resistance_values_observed":all(s["resistance_e_h_p"] is not None and
                           all(x is not None for x in s["resistance_e_h_p"]) for s in samples),
                       "mapping_scope":"single_cell_observed_sequence" if len(group["cells"])==1 else "aggregate_group_unassigned",
                       "hud_samples":samples,"provenance":observation["provenance"]})
    return result


def build_catalog(datasets):
    """Input pairs: an explicit stable public dataset label and parsed JSON document."""
    by_identity=defaultdict(list)
    seen=set()
    for dataset,doc in datasets:
        nonempty_string(dataset,"dataset")
        require(isinstance(doc,dict) and doc.get("schema_version")==1, f"{dataset}: unsupported schema")
        sources,records=doc.get("sources"),doc.get("records")
        require(isinstance(sources,dict) and isinstance(records,list) and records,
                f"{dataset}: missing evidence")
        for rec in records:
            o=normalize_record(rec,sources,dataset)
            rid=o["provenance"]["record_id"]
            require(rid not in seen,f"duplicate record ID: {rid}")
            seen.add(rid)
            identity=o["identity"]
            key=identity["round"],identity["tier"],identity["team"]
            by_identity[key].append(o)
    require(bool(by_identity),"empty evidence collection")
    geometry_catalog={}
    variants=[]
    for key,observations in sorted(by_identity.items()):
        obs=sorted(observations,key=lambda o:(o["provenance"]["dataset"],o["provenance"]["record_id"]))
        corroborations=[compare_repeats(a,b) for i,a in enumerate(obs) for b in obs[i+1:]]
        geo=obs[0]["geometry"]
        geo_hash=digest({"geometry_schema":1,"geometry":geo})
        gid="raid-visual-geometry-v1-"+geo_hash
        geometry_catalog[gid]={"geometry_id":gid,"geometry_sha256":geo_hash,**geo}
        # Prefer actual per-cell and complete sampled coverage; do not merge
        # numbers from independent runs or transfer observations across variants.
        def priority(o):
            targets=targets_for(o)
            return (sum(t["sample_count"] for t in targets if t["mapping_scope"]=="single_cell_observed_sequence"),
                    sum(t["sample_count"] for t in targets),
                    sum(t["sample_count"] for t in targets if t["all_resistance_values_observed"]),
                    o["provenance"]["source_year"],
                    o["provenance"]["record_id"])
        primary=max(obs,key=priority)
        targets=targets_for(primary)
        # Stable evidence fingerprint, not a native persistence key. Include
        # observed HUD values/cell-group boundaries/team scope, but not changing
        # prose, source timestamps or URLs. Preserve observed sample sequence.
        roster_identity={"roster_schema":1,"team":key[2],"groups":[
            {"cells":t["cells"],"mapping_scope":t["mapping_scope"],
             "hud_tuples":[hud_value(s) for s in t["hud_samples"]]}
            for t in targets]}
        roster_hash=digest(roster_identity)
        variant_id=f"raid-visual-variant-v1-R{key[0]}-T{key[1]}-{key[2]}v{key[2]}-{geo_hash}-roster-v1-{roster_hash}"
        variants.append({"variant_id":variant_id,**obs[0]["identity"],"geometry_id":gid,
                         "roster_sha256":roster_hash,
                         "theme_visual":primary["theme_visual"],
                         "activatable":False,
                         "roster_targets":targets,
                         "observations":[{k:o[k] for k in ("provenance","record_notes","groups")} for o in obs],
                         "corroborations":corroborations})
    return {"schema_version":1,"scope":"visual evidence targets, not native runtime records",
            "activation_supported":False,"geometry_catalog":sorted(geometry_catalog.values(),key=lambda g:g["geometry_id"]),
            "variants":variants,"record_count":len(seen)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("primary",type=Path)
    parser.add_argument("additional",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    data=[("raid_video_observations",json.loads(args.primary.read_text())),
          ("raid_additional_video_observations",json.loads(args.additional.read_text()))]
    result=build_catalog(data)
    content=json.dumps(result,indent=2,ensure_ascii=False,sort_keys=True,allow_nan=False)+"\n"
    if args.output:
        args.output.write_text(content)
    else:
        print(content,end="")


if __name__=="__main__":
    main()
