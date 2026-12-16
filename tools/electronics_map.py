"""Where each electronic part goes (motor not shown): top view of the cabinet floor, front view of the panel,
side cut-away. Positions come from the model's reference parts (run cat_feeder.py first).

  python tools/electronics_map.py   ->  docs/images/electronics_placement.png
"""
import os, sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as MP, FancyBboxPatch
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import cat_feeder as cf  # noqa: E402

COL = {"ctrl": "#3b6fb6", "power": "#d9822b", "sense": "#3f9b5a", "nfc": "#8e44ad", "io": "#7f7f7f"}


def bb(name):
    return trimesh.load(f"output/reference/{name}.stl").bounds


fig = plt.figure(figsize=(18, 12.5))
gs = fig.add_gridspec(2, 2, width_ratios=[1.35, 1], height_ratios=[1.25, 1])

# ------------------------------------------------------------------ 1. top view of the cabinet floor
ax = fig.add_subplot(gs[0, 0])
ax.add_patch(Rectangle((-cf.HW + cf.T, 2.5), 2 * (cf.HW - cf.T), cf.BAY_Y0 - 2.5, color="#f3efe6", zorder=0))
ax.add_patch(Rectangle((-cf.HW + cf.T, cf.BAY_Y0 + 2.4), 2 * (cf.HW - cf.T), cf.CY1 - cf.T - cf.BAY_Y0 - 2.4,
                       color="#eef2f7", zorder=0))
ax.add_patch(MP(np.array(cf.PLAN), closed=True, fill=False, lw=2, color="k"))
ax.add_patch(Rectangle((-cf.HW + cf.T, cf.BAY_Y0), 2 * (cf.HW - cf.T), 2.4, color="#555"))
ax.annotate("partition", (-97, cf.BAY_Y0 + 1), (-140, cf.BAY_Y0 + 1), fontsize=8, color="#555", va="center",
            arrowprops=dict(arrowstyle="-", color="#999", lw=0.8))
ax.text(-93, 28, "front area\n(under the\nbowl shelf)", fontsize=8, color="#8a7a5a", va="center")

floor = [("ref_arduino_mega2560", "Arduino Mega 2560", "ctrl"),
         ("ref_controller_pcb", "controller PCB\nESP32 + A4988 on headers", "ctrl"),
         ("ref_mp1584_1", "5V #1", "power"),
         ("ref_mp1584_2", "5V #2", "power"),
         ("ref_mp1584_3", "5V #3", "power"),
         ("ref_hx711_platform", "HX711 #1\n(platform)", "sense"),
         ("ref_hx711_bowl", "HX711 #2\n(bowl)", "sense")]
for ref, lab, c in floor:
    (x0, y0, _), (x1, y1, _) = bb(ref)
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=COL[c], alpha=0.28, ec=COL[c], lw=1.8))
    if ref == "ref_mp1584_1":
        ax.annotate("3x MP1584EN 12 V->5 V\n#1 ESP32, #2 Mega, #3 devices", (x1, y0), (135, 55), fontsize=8,
                    color=COL[c], weight="bold", va="center", arrowprops=dict(arrowstyle="->", color=COL[c]))
    if True:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, lab, fontsize=8.5, ha="center", va="center", color=COL[c], weight="bold")

# shelf-level parts (dashed), labels outside with leaders
for ref, lab, c, txy in (("ref_pn532_nfc", "PN532 NFC reader\nUNDER the bowl shelf\n(in nfc_holder)", "nfc", (135, 30)),
                         ("ref_loadcell_1kg", "1 kg load cell\nON the bowl shelf\n(higher up)", "sense", (135, 125))):
    (x0, y0, _), (x1, y1, _) = bb(ref)
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=COL[c], alpha=0.10, ec=COL[c], lw=1.8, ls="--"))
    ax.annotate(lab, (x1, (y0 + y1) / 2), txy, fontsize=8.5, color=COL[c], weight="bold", va="center",
                arrowprops=dict(arrowstyle="->", color=COL[c]))

# wall sockets / slots
(x0, y0, _), (x1, y1, _) = bb("ref_gx16_socket")
ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#bbb", alpha=0.5, ec="#777"))
ax.annotate("GX16 socket (platform cable)\non the right wall", (x1, (y0 + y1) / 2), (135, 170), fontsize=8,
            color="#444", va="center", arrowprops=dict(arrowstyle="->", color="#777"))
for ref, lab, tx in (("ref_dc_jack", "12 V jack", 105), ("ref_rocker_switch", "on/off switch", 55)):
    (x0, y0, _), (x1, y1, _) = bb(ref)
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#bbb", alpha=0.5, ec="#777"))
    ax.annotate(lab, ((x0 + x1) / 2, y1), (tx, 228), fontsize=8, color="#444", ha="center",
                arrowprops=dict(arrowstyle="->", color="#777"))
ax.annotate("ESP32 USB slot\n(left wall)", (-cf.HW, cf.USB_Y), (-150, cf.USB_Y + 32), fontsize=8, ha="center", color=COL["ctrl"],
            arrowprops=dict(arrowstyle="->", color=COL["ctrl"]))
ax.annotate("Mega USB slot\n(left wall)", (-cf.HW, cf.MEGA_USB_Y), (-140, cf.MEGA_USB_Y + 30), fontsize=8,
            color=COL["ctrl"], arrowprops=dict(arrowstyle="->", color=COL["ctrl"]))
ax.annotate("wires from the front\n(PN532, sensors, display)\npass the partition here", (60, cf.BAY_Y0 + 2), (135, 80),
            fontsize=8, color="#444", va="center", arrowprops=dict(arrowstyle="->", color="#777"))
ax.text(0, -12, "FRONT  (cat side)", ha="center", fontsize=10, weight="bold")
ax.text(0, 252, "BACK", ha="center", fontsize=10, weight="bold")
ax.set_xlim(-160, 230); ax.set_ylim(-22, 258); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("1. TOP VIEW of the cabinet floor\nblue area = electronics bay (under the electronics lid); "
             "dashed = higher up, at the bowl shelf", fontsize=11.5, weight="bold")

# ------------------------------------------------------------------ 2. front view of the panel
ax2 = fig.add_subplot(gs[0, 1])
hx = 85.5
ax2.add_patch(Rectangle((-hx, 0), 2 * hx, cf.H, fill=False, lw=2))
r = cf.OPEN_R
ax2.add_patch(FancyBboxPatch((-cf.OPEN_W / 2 + r, cf.OPEN_ZC - cf.OPEN_H / 2 + r), cf.OPEN_W - 2 * r, cf.OPEN_H - 2 * r,
                             boxstyle=f"round,pad={r}", fc="#f3efe6", ec="k"))
ax2.text(0, cf.OPEN_ZC, "cat window", ha="center", va="center", fontsize=10, color="#8a7a5a")
for ref, lab, c in (("ref_vl53l0x", "VL53L0X distance sensor\n(wakes the feeder)", "sense"),
                    ("ref_oled_ssd1306", "OLED display", "ctrl")):
    (x0, _, z0), (x1, _, z1) = bb(ref)
    ax2.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=COL[c], alpha=0.4, ec=COL[c], lw=1.8))
    ax2.annotate(lab, ((x0 + x1) / 2, z1), ((x0 + x1) / 2, 288), ha="center", fontsize=9, color=COL[c], weight="bold",
                 arrowprops=dict(arrowstyle="->", color=COL[c]))
(x0, y0, _), (x1, y1, _) = bb("ref_pn532_nfc")
ax2.add_patch(Rectangle((x0, 30), x1 - x0, 24, fc="none", ec=COL["nfc"], ls="--", lw=1.5))
ax2.annotate("PN532: behind the panel,\nunder the shelf, below the sill", (0, 30), (0, -30), ha="center",
             fontsize=9, color=COL["nfc"], arrowprops=dict(arrowstyle="->", color=COL["nfc"]))
ax2.set_xlim(-130, 130); ax2.set_ylim(-48, 310); ax2.set_aspect("equal"); ax2.axis("off")
ax2.set_title("2. FRONT VIEW (what the cat sees)\nsensor + display screw to the INSIDE of the panel", fontsize=11.5,
              weight="bold")

# ------------------------------------------------------------------ 3. side cut-away
ax3 = fig.add_subplot(gs[1, :])


def side(ref, c, alpha=0.4):
    (_, y0, z0), (_, y1, z1) = bb(ref)
    ax3.add_patch(Rectangle((y0, z0), y1 - y0, z1 - z0, fc=COL[c], alpha=alpha, ec=COL[c], lw=1.5))
    return (y0 + y1) / 2, (z0 + z1) / 2


ax3.plot([cf.CY0, cf.CY1, cf.CY1, cf.CY0], [0, 0, cf.H, cf.H], color="k", lw=2)
ax3.plot([0, 0], [0, 60], color="#c0603a", lw=4); ax3.plot([0, 0], [235, cf.H], color="#c0603a", lw=4)
ax3.text(-4, 150, "cat window", rotation=90, ha="right", va="center", fontsize=8, color="#8a7a5a")
ax3.add_patch(Rectangle((cf.P_SPEC[2], cf.PTOP_Z0), cf.P_SPEC[3] - cf.P_SPEC[2], 2.5, color="#5d8a63"))
ax3.add_patch(Rectangle((cf.P_SPEC[2], 0), cf.P_SPEC[3] - cf.P_SPEC[2], 2.5, color="#888"))
ax3.text(-178, 47, "platform (the cat stands here)", ha="center", fontsize=9, color="#5d8a63")
y, z = side("ref_loadcell_10kg", "sense")
ax3.annotate("10 kg load cell (under the platform)", (y, z), (-330, 80), fontsize=9, color=COL["sense"],
             weight="bold", va="center", arrowprops=dict(arrowstyle="->", color=COL["sense"]))
ax3.add_patch(Rectangle((6, cf.SH_Z), 159, 2.5, color="#999"))
ax3.text(168, cf.SH_Z + 1, "bowl shelf", fontsize=8, va="center", color="#666")
(_, by0, bz0), (_, by1, bz1) = bb("ref_bowl")
ax3.add_patch(Rectangle((by0, bz0), by1 - by0, bz1 - bz0, fc="#ddd", ec="#aaa"))
ax3.text((by0 + by1) / 2, (bz0 + bz1) / 2, "food bowl", ha="center", va="center", fontsize=8, color="#777")
y, z = side("ref_loadcell_1kg", "sense")
ax3.annotate("1 kg load cell\n(on the shelf, under the bowl)", (y, z), (215, 150), fontsize=9, color=COL["sense"],
             weight="bold", arrowprops=dict(arrowstyle="->", color=COL["sense"]))
y, z = side("ref_pn532_nfc", "nfc", alpha=0.7)
ax3.annotate("PN532 NFC reader under the front of the shelf,\nantenna facing UP toward the cat's neck",
             (y, z), (-330, 110), fontsize=9, color=COL["nfc"], weight="bold",
             arrowprops=dict(arrowstyle="->", color=COL["nfc"]))
side("ref_vl53l0x", "sense", 0.9); side("ref_oled_ssd1306", "ctrl", 0.9)
ax3.annotate("VL53L0X + OLED (inside of the front panel, at the top)", (3, 250), (-330, 250), fontsize=9,
             weight="bold", color="#444", va="center", arrowprops=dict(arrowstyle="->", color="#444"))
ax3.add_patch(Rectangle((cf.BAY_Y0, cf.BAY_Z1), cf.CY1 - cf.T - cf.BAY_Y0, 2.5, color="#5b6573"))
ax3.add_patch(Rectangle((cf.BAY_Y0, 0), 2.4, cf.BAY_Z1, color="#555"))
for ref, c in (("ref_arduino_mega2560", "ctrl"), ("ref_controller_pcb", "ctrl"), ("ref_mp1584_1", "power"),
               ("ref_hx711_platform", "sense")):
    side(ref, c, 0.3)
ax3.annotate("ELECTRONICS BAY: Mega, controller PCB (ESP32, A4988),\n3x MP1584EN, 2x HX711\n(on the floor, under the electronics lid)",
             (150, 20), (215, 20), fontsize=9, color=COL["ctrl"], weight="bold", va="center",
             arrowprops=dict(arrowstyle="->", color=COL["ctrl"]))
ax3.text(-178, -22, "FRONT (cat)", ha="center", fontsize=10, weight="bold")
ax3.text(cf.CY1, -22, "BACK", ha="center", fontsize=10, weight="bold")
ax3.set_xlim(-340, 400); ax3.set_ylim(-35, 285); ax3.set_aspect("equal"); ax3.axis("off")
ax3.set_title("3. SIDE CUT-AWAY (seen from the right side)", fontsize=11.5, weight="bold")

fig.legend(handles=[Line2D([], [], color=COL[k], lw=8, alpha=0.5, label=l) for k, l in
                    (("ctrl", "controllers / display"), ("power", "power / motor driver"),
                     ("sense", "sensors / load cells"), ("nfc", "NFC reader"), ("io", "sockets on the walls"))],
           loc="lower center", ncol=5, fontsize=10, frameon=False)
fig.suptitle("Smart Cat Feeder: where each electronic part goes (motor not shown)", fontsize=16, weight="bold")
fig.tight_layout(rect=(0, 0.03, 1, 0.96))
os.makedirs("docs/images", exist_ok=True)
fig.savefig("docs/images/electronics_placement.png", dpi=110)
print("docs/images/electronics_placement.png")
