SMART CAT FEEDER v9 - FLAT-PACK BUILD (3 mm PVC sheet, CNC ROUTER)
===================================================================

Everything is now a flat 3 mm sheet part EXCEPT two printed parts:
  auger_tube.stl and auger_screw.stl  (final_files/FINAL_3D_PRINT/already_printed/ - unchanged from v8)

All other v8 printed parts are NOT needed any more:
  cabinet_lower, cabinet_upper, roof, front_panel_lower/upper, motor_cover, cable_duct, electronics_lid,
  platform_base_far/near, platform_top_far/near, platform_spacer, bowl_shelf, bowl_spacer, bowl_plate,
  nfc_holder, nfc_clips, expansion_plate, hopper_adapter.

!! CUT THE PVC ON A CNC ROUTER, NOT A LASER !!
Laser-cutting PVC releases chlorine and hydrochloric-acid gas: harmful to breathe, and it destroys the laser.
These DXF/SVG files are made for a router with a 3.175 mm (1/8") end mill: every slot corner and every tab root
has a small round relief so the tabs go all the way in. (Acrylic or MDF could be laser cut from the same files.)

FILES
  sheet_1_1220x2440.dxf / .svg     everything on ONE full 8 x 4 ft PVC board (uses about a quarter of it)
  sheet_1..4_600x400.dxf / .svg    the same parts on four 600 x 400 mm pieces
  sheets_preview_*.png             pictures of the layouts
  parts.txt                        every part with its size
  clash_check.txt                  3D check of every part against every other part and the bought parts
  Layer CUT (red) = cut through.  Layer MARK (blue) = part names + glue outlines: engrave lightly
  (0.3 mm) or just transfer them with a pencil. Do NOT cut the blue lines.

Tell the CNC shop: 3 mm PVC, cut on the line (no offset in the drawing: the CAM software adds the tool
offset; outside contours = outside, holes/slots = inside), 3.175 mm bit.
Measure your sheet first. If it is not 3.0 mm, regenerate:  python tools/flatpack_v9.py --thick 2.8

ALREADY CUT - REUSE (v8 flat parts, same holes):
  P1 + P2 platform top, S1 + S2 bowl shelf, B riser (2), acrylic hopper + hopper lid.
  The old v8 front panel (FP, 171 mm wide) and electronics lid (EL + C collars) do NOT fit v9: the new box
  is square, so a new FP is on the sheet.

HOW IT GOES TOGETHER
  Box:      200 x 200.5 x 265 mm. Two side walls (SL, SR), front panel (FP), floor (FL) and upper back (BU)
            lock together with tabs and slots and are glued.
  Roof:     RF is a LIFT-OFF lid. Strips underneath (RL1, RL2, RLB) keep it from sliding. No screws:
            lift the roof to reach the inside.
  Drawer:   all electronics sit on a pull-out tray (TR) glued to the drawer door (DR). Two M3 screws hold it.
            Unscrew, pull it out backwards, and the Mega USB, the ESP32 and every connector are in your hand.
  Dust lid: DL covers the drawer, so crumbs from the bowl never reach the boards.
  Shelf:    the v8 bowl shelf (S1 + S2) sits on two glued ledges (LG, 2 layers each side), 4 screws.
  Platform: the base is 2 glued layers (PB1 + PB2); the load-cell block and spacer are stacks of 3 small
            squares; the overload stops are brass standoffs with the same adjustable M3 screws.

GLUE
  Rigid PVC sheet: PVC solvent cement (the one used for PVC pipe, e.g. clear PVC cement).
  PVC foam board (Sintra / Celuka type): medium CA (super glue) or 2-part epoxy; solvent cement also works.
  Dry-fit every joint first. Glue in a ventilated room. Let the box cure 24 h before loading it.

EXTRA HARDWARE for v9 (on top of the v8 list)
  Brass M3 hex standoffs, female-female, 10 mm ........ 10   (Arduino Mega 6, controller PCB 4)
  Brass M3 hex standoffs, female-female, 25 mm ........  4   (platform overload posts)
  M3 x 6 screws ....................................... 20   (standoffs on the tray: 10 below, 10 on top)
  M3 x 8 screws .......................................  4   (posts, from under the platform base)
  M3 x 12 screws ......................................  2   (drawer door)
  M3 x 10 screws ......................................  4   (platform lugs 2, motor cover 2)
  M3 x 20 screws ......................................  2   (NFC holder, replaces the M3 x 16)
  M3 nuts .............................................  8   (4 of them GLUED in place, see steps)
  Self-tapping screws 3 x 16 mm (pan head) ............  4   (bowl shelf into the ledges)
  Mini zip ties 2.5 mm ................................  4   (HX711 2 + spare)
  Female header strips 2.54 mm, 40 pin ................  2   (ESP32 2 x 15, A4988 2 x 8 on the controller PCB)
  Double-sided foam tape ..............................  a little (under the 3 MP1584EN and 2 HX711 boards)
  PVC cement or CA / epoxy ............................  1
  No longer needed: wood screws 3 x 6 (still needed for the aluminium angles), M2 x 8 for the OLED (still needed).

BUILD STEPS (picture: docs/images/v9_flatpack_exploded.png, same numbers)
 0. Before any glue: glue an M3 nut over each of these holes, on the INSIDE face (CA or epoxy, keep glue out
    of the thread): FP platform-lug holes (2, near the bottom), DS1 + DS2 door-stop holes (2).
    Mount the OLED (M2 + nuts as spacers) and the VL53L0X (M3 + nuts as spacers, centred above the window,
    sensor chip facing out through the small window in FP) on FP now: later you
    only reach them through the window.
 1. Left wall SL flat on the table, inside up. Push in the floor FL and the front panel FP; glue.
 2. Drawer housing: partition PT (wire notches down) into the floor and SL; door stops DS1/DS2 at the back
    corners (nut side toward the front); glue the guides G1/G2 on the floor on their blue outlines;
    dust lid DL on top of PT and the door stops, cable slots at the back.
 3. Shelf ledges: LG1 + LG2 glued together, LG3 + LG4 glued together, push into the side-wall slots.
    Tube cradle TC (round cut-out up) into its slots near the top.
 4. Right wall SR: lower it onto all the tabs at once (helper: hold the box on its left side). Glue every
    joint, check the box is square (measure both diagonals of the open top), let it cure.
 5. Upper back BU into the back slots, glue. Auger tube in from the top: flange against BU, front end in
    the cradle. NEMA 17 outside, 4 M3 screws through tube flange + BU into the motor (as v8). Slide the
    auger screw onto the shaft from inside (D-flat). Motor wires in through the slot under the flange.
 6. Motor cover: glue MS1, MS2, MT1 (top), MT2 (bottom), MK (back, vents) into the flange MF.
    2 x M3 x 10 through MF and BU, nuts inside (reach in from the top, roof off).
 7. NFC + bowl: PN532 parts side DOWN in the pocket of NF1 + NF2 (glued together), NC under it,
    2 x M3 x 20 up through NC, NF, S1, S2, nut on top. S1 + S2 (+ B risers) as v8 with the 1 kg cell.
    Set the shelf on the ledges, 4 self-tapping 3 x 16 into the ledges. On the cell's free end:
    BS1 + BS2, BP1 + BP2 (glued, BP2 on top), BR ring glued on its outline; 2 x M4 x 16 (heads in BP2).
 8. Drawer: glue the runners RN1/RN2 under the tray on their outlines, push tray + runners into the door
    DR and glue square. Mount: Mega on 10 mm standoffs; the controller PCB (final_files/v9_PCB_single_layer: ESP32 and
    A4988 in female headers) on 10 mm standoffs; the 3 MP1584EN 5 V modules on foam tape on
    their 3 marked spots, the HX711s on foam tape + a zip tie each; 12 V jack, rocker switch and GX16 socket in the door. Wire it, slide it in, 2 x M3 x 12.
    Leave ~30 cm slack on the motor, 1 kg cell, NFC, OLED and VL53L0X leads so the drawer can come out.
 9. Roof: glue RL1, RL2, RLB under RF on their outlines; glue SK1 + SK2 + SK3 on top round the hole.
10-11. Hopper (acrylic, unchanged) stands in the socket; hopper lid on top.
12. Platform: glue PB1 + PB2 (PB1 underneath: it has the big holes). Glue the lugs LU1/LU2 into the
    tongues, then PK1-3 on the block outline. 10 kg cell: 2 x M5 x 20 from below. Posts: 25 mm standoffs,
    M3 x 8 from below; M3 x 12 socket screw on top of each (the stop). PS1-3 on the cell's free end.
13. Platform top P1 + P2 (already cut) with the aluminium angles as v8, 2 x M4 x 20 countersunk.
    Set the 4 stops to 0.5 mm with the 2.5 mm hex key through the top (as v8). Lug bolts M3 x 10 to FP.
    The platform cable goes round the right side to the GX16 socket in the drawer door.

CHANGES vs v8 that matter
  * The bowl now sits FLAT (no 15 deg tilt): a flat seat is far simpler in sheet. The outlet still drops
    into the bowl (outlet at Y 125, bowl rim reaches Y 154).
  * Electronics moved from a sealed bay under the shelf to the pull-out drawer (same boards, new places).
  * The GX16 platform socket, 12 V jack and switch are on the drawer door.
  * Platform top is 1.5 mm lower (36.7 instead of 38.2), walking surface 42.7.
  * Box depth 200.5 (the back panel moved 0.5 mm so the printed tube flange sits flat on it).
  * The VL53L0X distance sensor is now CENTRED above the bowl window (v8: 45 mm to the left). Its ~25 deg
    cone now covers the approach evenly, so a cat coming from either side wakes the feeder at 400 mm.
