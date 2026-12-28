"""Checks the exported ship against docs/ASSET-CONTRACT.md; exits non-zero on any failure. Arguments: raw.glb compressed.glb"""
import json
import struct
import sys
from pathlib import Path

raw, packed = (Path(p) for p in sys.argv[sys.argv.index("--") + 1:][:2])
NODES = {"hull", "superstructure", "funnel_1", "funnel_2", "funnel_3", "funnel_4", "fittings", "railings", "rigging", "windows",
         "boat_30", "boat_cutter", "boat_collapsible", "stays_1", "stays_2", "stays_3", "stays_4"}
MATS = {"hull_black", "hull_red", "hull_gold", "white", "deck_wood", "deck_steel", "funnel_buff", "funnel_black", "wood", "metal_dark",
        "metal_grey", "brass", "bronze", "rope", "canvas", "glass"}
LIT = {"hull", "superstructure", "funnel_1", "funnel_2", "funnel_3", "funnel_4", "fittings"}


def head(p):
    b = p.read_bytes()
    return json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])


bad = []
for p in (raw, packed):
    j = head(p)
    top = {j["nodes"][k]["name"]: j["nodes"][k] for k in j["scenes"][0]["nodes"]}
    if missing := NODES - set(top):
        bad.append(f"{p.name}: missing nodes {missing}")
    if extra := {m["name"] for m in j["materials"]} - MATS:
        bad.append(f"{p.name}: unknown materials {extra}")
    prims = tris = 0
    for name, n in top.items():
        for k in n.get("children", []):
            for q in j["meshes"][j["nodes"][k]["mesh"]]["primitives"]:
                prims += 1
                tris += j["accessors"][q["indices"]]["count"] // 3
                at = q["attributes"]
                if name in LIT and "TEXCOORD_1" not in at:
                    bad.append(f"{p.name}: {name} has no TEXCOORD_1")
                if (name == "windows") != ("COLOR_0" in at):
                    bad.append(f"{p.name}: COLOR_0 wrong on {name}")
                if name == "windows" and "TEXCOORD_0" not in at:
                    bad.append(f"{p.name}: windows have no TEXCOORD_0")
    size = p.stat().st_size / 1e6
    print(f"[check] {p.name}: {tris} triangles, {prims} primitives, {size:.2f} MB")
    if tris > 450_000: bad.append("over 450k triangles")
    if prims > 44: bad.append(f"{prims} primitives, limit 40 plus the four funnel stays")
    if p == packed and size > 5: bad.append("over 5 MB")
if bad:
    print("FAIL " + "\nFAIL ".join(bad)); sys.exit(1)
print("[check] passes the contract")
