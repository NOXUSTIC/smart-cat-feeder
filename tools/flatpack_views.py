"""3D images of the v9 flat-pack build (run tools/flatpack_v9.py first).

  python tools/flatpack_views.py
    -> docs/images/v9_flatpack_assembled.png   front, rear, cut-away, labelled
    -> docs/images/v9_flatpack_exploded.png    exploded assembly with numbered steps

Uses the three.js page from tools/build_views.py (headless Chrome).
"""
import base64, json, os, subprocess, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import cat_feeder as cf  # noqa: E402
import hopper_v8 as hv  # noqa: E402

FP_DIR = os.path.join(HERE, "output", "flatpack_v9")
IMG = os.path.join(HERE, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
src = open(os.path.join(HERE, "tools", "build_views.py"), encoding="utf-8").read()
i0 = src.index('PAGE = r"""') + len('PAGE = r"""')
PAGE = src[i0:src.index('"""', i0)]

KIND = {
    "print": ("#e8833a", 1.0, "3D printed (auger tube + screw only)"),
    "pvc": ("#d9d4c9", 1.0, "3 mm PVC, NEW flat parts"),
    "reuse": ("#9fb8cf", 1.0, "3 mm PVC, already cut (v8, reuse)"),
    "acrylic": ("#7fc4ef", 0.38, "Acrylic hopper (already cut)"),
    "bought": ("#4a4f57", 1.0, "Bought parts"),
}
REUSE = {"P1", "P2", "S11", "S1", "S2", "B1", "B2"}
MESH = {}
for f in sorted(os.listdir(os.path.join(FP_DIR, "3d"))):
    n = f[:-4]
    MESH[n] = (trimesh.load(os.path.join(FP_DIR, "3d", f)), "reuse" if n in REUSE else "pvc")
for f in sorted(os.listdir(os.path.join(FP_DIR, "3d_ref"))):
    n = f[:-4]
    MESH[n] = (trimesh.load(os.path.join(FP_DIR, "3d_ref", f)), "print" if n.startswith("auger") else "bought")

# acrylic hopper (v8, unchanged) sits 0.5 mm higher: the v9 roof is 3 mm instead of 2.5
DZ = cf.H + 3.0 - hv.Z_ROOF


def slab(pts, z0, z1):
    p = np.asarray(pts, float)[:, :2]
    return trimesh.convex.convex_hull(np.vstack([np.c_[p, np.full(len(p), z0)], np.c_[p, np.full(len(p), z1)]]))


zt = hv.Z_ROOF + hv.BOX_H
walls = [slab([hv.OUTER[i], hv.OUTER[(i + 1) % 8], hv.INNER[(i + 1) % 8], hv.INNER[i]], hv.Z_ROOF, zt) for i in range(8)]
faces = []
for _, P in hv.funnel_faces():
    P = np.asarray(P, float)
    nrm = np.cross(P[1] - P[0], P[2] - P[0]); nrm /= np.linalg.norm(nrm)
    if nrm[2] < 0:
        nrm = -nrm
    faces.append(trimesh.convex.convex_hull(np.vstack([P, P - nrm * hv.T])))
nx, ny0, ny1, T = hv.SLOT_X / 2, hv.YC - hv.SLOT_Y / 2, hv.YC + hv.SLOT_Y / 2, hv.T
neck = [trimesh.creation.box(bounds=b) for b in (
    ((-nx - T, ny0 - T, hv.Z_NECK0), (nx + T, ny0, hv.ZB)), ((-nx - T, ny1, hv.Z_NECK0), (nx + T, ny1 + T, hv.ZB)),
    ((-nx - T, ny0, hv.Z_NECK0), (-nx, ny1, hv.ZB)), ((nx, ny0, hv.Z_NECK0), (nx + T, ny1, hv.ZB)))]
hop = trimesh.util.concatenate(walls + faces + neck); hop.apply_translation((0, 0, DZ))
MESH["acrylic_hopper"] = (hop, "acrylic")
lid = trimesh.util.concatenate([slab(cf.PLAN, zt, zt + T), slab(cf.oct_inset(cf.PLAN_SPEC, T + 0.4), zt - T, zt),
                                trimesh.creation.box(bounds=((-30, cf.CY1 / 2 - 4.5, zt + T), (30, cf.CY1 / 2 + 4.5, zt + T + 14)))])
lid.apply_translation((0, 0, DZ))
MESH["acrylic_lid"] = (lid, "acrylic")


def has(prefix):
    return sorted(n for n in MESH if n == prefix or (n.startswith(prefix) and n[len(prefix):].isdigit()))


GROUPS = [  # step, title, exploded offset, members
    (1, "Left wall + floor + front panel (sensors on the front panel first)", (0, 0, 0),
     has("SL") + has("FL") + has("FP") + ["ref_vl53l0x", "ref_oled_ssd1306"]),
    (2, "Drawer housing: partition, door stops, guides, dust lid", (0, 0, 0), has("PT") + has("DS") + has("G") + has("DL")),
    (3, "Shelf ledges + tube cradle", (0, 0, 0), has("LG") + has("TC")),
    (4, "Right wall closes the box", (330, -60, 0), has("SR")),
    (5, "Upper back + auger tube + motor", (0, 0, 0), has("BU") + ["auger_tube", "auger_screw", "ref_nema17_stepper"]),
    (6, "Motor cover (glued box, 2 screws)", (0, 150, 0), has("MF") + has("MS") + has("MT") + has("MK")),
    (7, "NFC holder + reader, shelf, 1 kg cell, bowl plate, bowl", (0, 0, 0),
     has("NF") + has("NC") + ["ref_pn532_nfc"] + has("S1") + has("S2") + has("B") + ["ref_loadcell_1kg"] +
     has("BS") + has("BP1") + has("BP2") + has("BR") + ["ref_bowl"]),
    (8, "Drawer: tray, runners, door + all electronics", (0, 330, -20),
     has("TR") + has("RN") + has("DR") + ["ref_arduino_mega2560", "ref_standoffs", "ref_perfboard_esp32_a4988",
                                          "ref_mp1584_1", "ref_mp1584_2", "ref_mp1584_3", "ref_hx711_platform", "ref_hx711_bowl", "ref_dc_jack",
                                          "ref_rocker_switch", "ref_gx16_socket"]),
    (9, "Roof lid (locator strips under, hopper socket on top)", (0, 0, 130), has("RF") + has("RL") + has("RLB") + has("SK")),
    (10, "Hopper (acrylic, already cut)", (0, 0, 230), ["acrylic_hopper"]),
    (11, "Hopper lid", (0, 0, 300), ["acrylic_lid"]),
    (12, "Platform base, lugs, cell block, 10 kg cell, spacer, stop posts", (0, -260, 0),
     has("PB1") + has("PB2") + has("LU") + has("PK") + has("PS") + ["ref_loadcell_10kg", "ref_stop_standoffs"]),
    (13, "Platform top (already cut) + aluminium angles", (0, -260, 100), has("P1") + has("P2") + ["ref_alu_angles"]),
]
grouped = {m for g in GROUPS for m in g[3]}
missing = set(MESH) - grouped
assert not missing, f"meshes not in a group: {missing}"


def payload(explode):
    data, index, shade = [], {}, {}
    for step, _, off, members in GROUPS:
        for n in members:
            m, kind = MESH[n]
            v = m.vertices[m.faces].reshape(-1, 3).astype(np.float32)
            if explode:
                v = v + np.array(off, np.float32)
            col, op, _ = KIND[kind]
            k = shade.get(kind, 0); shade[kind] = k + 1
            index[n] = len(data)
            data.append({"name": n, "pos": base64.b64encode(v.tobytes()).decode(), "color": col, "opacity": op,
                         "kind": "bought" if kind == "bought" else kind, "tone": (k % 3)})
    return data, index


def render(png, W, H, data, cfg):
    kinds = {k: [v[0], v[1], v[2]] for k, v in KIND.items()}
    html = (PAGE.replace("__DATA__", json.dumps(data)).replace("__CFG__", json.dumps(cfg))
            .replace("__KIND__", json.dumps(kinds)).replace("__W__", str(W)).replace("__H__", str(H)))
    page = os.path.join(FP_DIR, "_views.html")
    open(page, "w", encoding="utf-8").write(html)
    subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                    "--hide-scrollbars", f"--window-size={W},{H}", "--virtual-time-budget=90000",
                    f"--screenshot={png}", "file:///" + page.replace("\\", "/")], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(page)
    print("wrote", png)


def lab(ix, names, text, small="", **kw):
    kind = MESH[names[0]][1]
    return {"ids": [ix[n] for n in names], "text": text, "small": small, "kind": kind, **kw}


if __name__ == "__main__":
    data, ix = payload(False)
    N, U, Bt, A, Pr = "new PVC", "PVC, already cut", "bought", "acrylic", "printed"
    views = [
        {"rect": [0, 0, 1000, 1400], "target": [0, -120, 200], "dir": [-700, -900, 560], "half": 400,
         "title": "Front", "labels": [
            lab(ix, ["acrylic_lid"], "Hopper lid", A), lab(ix, ["acrylic_hopper"], "Hopper", A),
            lab(ix, has("RF"), "Roof (lift-off lid)", N, side="L"),
            lab(ix, has("SL"), "Side wall", N, side="L", zmax=200),
            lab(ix, has("FP"), "Front panel", N, side="R"),
            lab(ix, ["ref_oled_ssd1306"], "OLED display", Bt, side="R"),
            lab(ix, ["ref_vl53l0x"], "Distance sensor", Bt, side="R"),
            lab(ix, ["ref_bowl"], "Food bowl", Bt, side="R"),
            lab(ix, has("P2"), "Platform top", U + " (2 layers)", side="R"),
            lab(ix, has("PB1"), "Platform base", N + " (2 layers)", side="L", zmax=4)]},
        {"rect": [1000, 0, 800, 1400], "target": [0, 40, 200], "dir": [700, 900, 520], "half": 360,
         "title": "Rear", "labels": [
            lab(ix, ["acrylic_hopper"], "Hopper", A), lab(ix, has("MK"), "Motor cover", N),
            lab(ix, has("BU"), "Upper back", N, side="L"),
            lab(ix, has("DR"), "Drawer door (2 screws)", N, side="L"),
            lab(ix, ["ref_dc_jack", "ref_rocker_switch"], "12 V jack + switch", Bt),
            lab(ix, ["ref_gx16_socket"], "Platform cable socket", Bt)]},
        {"rect": [1800, 0, 900, 1400], "target": [0, 40, 180], "dir": [1000, -250, 260], "half": 330, "section": True,
         "title": "Cut-away (left half)", "labels": [
            lab(ix, ["auger_tube"], "Auger tube", Pr, side="R"), lab(ix, ["auger_screw"], "Auger screw", Pr, side="R"),
            lab(ix, ["ref_nema17_stepper"], "Stepper motor", Bt, side="R"),
            lab(ix, has("TC"), "Tube cradle", N, side="L"),
            lab(ix, has("SK"), "Hopper socket (3 layers)", N, side="R"),
            lab(ix, has("BP2"), "Bowl plate (2 layers)", N, side="L"),
            lab(ix, ["ref_loadcell_1kg"], "1 kg load cell", Bt, side="R"),
            lab(ix, has("S2"), "Bowl shelf", U, side="L"),
            lab(ix, has("LG"), "Shelf ledges", N, side="R"),
            lab(ix, has("NF") + has("NC"), "NFC holder (3 layers)", N, side="L"),
            lab(ix, has("DL"), "Dust lid", N, side="R"),
            lab(ix, has("TR"), "Drawer tray", N, side="R"),
            lab(ix, ["ref_arduino_mega2560"], "Arduino Mega", Bt, side="L"),
            lab(ix, has("PT"), "Partition", N, side="L")]},
    ]
    render(os.path.join(IMG, "v9_flatpack_assembled.png"), 2700, 1500, data,
           {"views": views, "legend": [40, 1440], "title": "", "title_at": [0, 0]})

    data, ix = payload(True)
    ex = []
    for s, t, off, members in GROUPS:
        main = members[0]
        side = "R" if s in (4, 5, 6, 8, 9, 10, 11) else "L"
        ex.append({"ids": [ix[main]], "text": f"<b>{s}</b> &nbsp;" + t.split(" (")[0].split(":")[0],
                   "small": KIND[MESH[main][1]][2], "kind": MESH[main][1], "side": side})
    views = [{"rect": [0, 0, 1900, 1940], "target": [60, -150, 260], "dir": [800, -900, 560], "half": 700,
              "title": "v9 flat-pack assembly (exploded) - build from 1 to 13", "labels": ex}]
    render(os.path.join(IMG, "v9_flatpack_exploded.png"), 2700, 2000, data,
           {"views": views, "legend": [40, 1950], "steps": [(s, t) for s, t, _, _ in GROUPS], "steps_at": [1930, 120],
            "title": "", "title_at": [0, 0]})
