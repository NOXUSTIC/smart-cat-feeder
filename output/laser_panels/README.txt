LASER-CUT FLAT PARTS (v8) - 3 mm MDF or plywood
================================================

These replace 6 printed parts with flat laser-cut ones. Everything else stays 3D-printed.

  Laser part                         Replaces (do NOT print these)            Size (mm)        Qty
  FP  front panel                    front_panel_lower + front_panel_upper    171 x 265        1
  EL  electronics lid                electronics_lid                          195 x 137        1
  C   cable collar                   (part of electronics_lid)                21 x 15          2
  S1  bowl shelf, lower layer        bowl_shelf                               192 x 159        1
  S2  bowl shelf, upper layer        bowl_shelf                               192 x 159        1
  B   load-cell riser                (part of bowl_shelf)                     31 x 20          2
  P1  platform top, lower layer      platform_top_far + platform_top_near     200 x 340        1
  P2  platform top, upper layer      platform_top_far + platform_top_near     200 x 340        1

SHEETS (pick one)
  2 sheets of 600 x 400 mm (23.6 x 15.7 in): sheet_1_600x400 + sheet_2_600x400
     sheet 2 is half empty: the laser shop can put the hopper lid (laser_files/lid_only) there
  1 sheet of 900 x 600 mm (35.4 x 23.6 in): sheet_1_900x600
  DXF and SVG are the same drawing. Red = cut, blue = engrave (part labels). Kerf compensation 0.15 mm.
  Labels are engraved on faces that end up hidden (inside of the front panel, underside of the walking surface).
  Re-run for another kerf / sheet:  python tools/laser_panels.py --kerf 0.2 --sheet 600x400

GLUE AND SCREWS
  Glue: wood glue (PVA). Spread thin, press the layers flat under weights for 1 hour, let it cure overnight.
  Use the screw holes to line the layers up: push screws through while the glue sets.

  FP front panel
    - Pan-head M3 x 10 into the cabinet bosses (8 places: 4 corners + 4 beside the window).
      The printed panel had countersunk corners; the MDF panel uses pan heads.
    - Platform lugs: M3 x 10 + nut (2 places, bottom).
    - VL53L0X: M3 x 10 + nut, with 2 M3 washers (about 1 mm) between the panel and the sensor board.
    - OLED: M2 x 8, with an M2 nut on each screw between the panel and the board (as a 1.6 mm spacer).
    - The engraved face (labels) goes INSIDE, toward the bowl.
  EL electronics lid
    - Glue the two C collars on top of each other round the cable hole (engraved face up).
    - 4x M3 x 8 pan head into the bay ledges.
  S1 + S2 bowl shelf (6 mm)
    - Glue S2 on S1 (labels up on both, holes lined up). Glue the two B risers on S2 on the engraved
      rectangle, holes lined up.
    - 1 kg load cell: the same M4 screws as the printed shelf, from below through S1 + S2 + B (12 mm, as before).
    - 4x M3 x 12 into the cabinet rails (sides).
    - NFC holder: 2x M3 x 16 up through the clip, the holder and the shelf, with an M3 nut on top.
  P1 + P2 platform top (6 mm)
    - Glue P2 on P1: P2's engraved face DOWN (onto P1), P1's engraved face up. The two 8.6 mm holes in P2
      sit over the two 4.5 mm holes in P1.
    - 2x M4 x 20 (pan or countersunk head) down through P2/P1 and the printed platform_spacer into the 10 kg cell.
      The heads sink into the 8.6 mm holes.
    - Put a rubber mat or non-slip paint on top: cats dislike slippery floors.
    - STIFFENERS (needed): 6 mm MDF on one central load cell bends 2-5 mm under a heavy cat, which lands it
      on the overload stops (1 mm gap) and makes the cat weigh light. Fix it with 2 aluminium angles:
        2x aluminium angle 20 x 20 x 2 mm, 288 mm long (cut from a 1 m length).
        Under P1, running front to back, flat flange against P1, upright leg on the OUTER side, pointing down.
        Inner edge of the flange at 60 mm left and right of the platform centre line (x = 60..80 mm).
        Start 27 mm from the back (far) edge of P1 and stop 25 mm from the front edge.
        (Longer hits the far overload posts; the 3D check is clear at this size.)
        Fix each one with epoxy plus 4x 3 x 6 mm wood screws (2 mm through the angle + 4 mm into the MDF).
        Never longer than 7 mm, or the tip comes through the 6 mm top. Drill 3 mm holes in the angle first.
      With the angles the platform bends well under 0.1 mm. Re-run the scale calibration afterwards
      (the angles add about 120 g; tare takes it out).
    - CORNER STOPS (adjustable): the 4 posts in the printed base are short (top at 32 mm) and each takes an
      M3 x 12 socket cap screw, screwed into the 2.6 mm hole in the post (it cuts its own thread). The screw
      head is the stop. Glue an M3 washer under P1 over each post (centred on the small 3 mm hole).
      Set them on the finished platform, with a 2.5 mm hex key through the 3 mm holes in the top:
        1. Platform empty, power on, watch the platform reading.
        2. Turn the screw anticlockwise (head rises) until the reading drops: the head is touching.
        3. Turn it back clockwise exactly ONE full turn (M3 = 0.5 mm per turn) -> 0.5 mm gap.
        4. All 4 corners. Test: a 5 kg bag on each corner in turn must read the same (a corner that reads
           low is touching: back that screw off a little). The mat covers the holes.
      Picture: docs/images/overload_stop_closeup.png

SEAL THE MDF
  MDF swells when it gets wet. Before assembly, seal every part, edges too, with polyurethane varnish or
  primer + paint (2 coats). Use a food-safe finish on the shelf.

WHAT CHANGES COMPARED WITH THE PRINTED PARTS
  - The front panel is one piece and 0.5 mm thicker (toward the cat), so the platform sits 0.5 mm further
    forward. That is the only contact found by the 3D check (clash_check.txt): the platform lugs touch the
    thicker panel 0.5 mm earlier.
  - The platform's walking surface is 3.5 mm higher (its underside stays where the printed one was, so the
    printed base and spacer are unchanged; the corner stops are now adjustable screws, see above). The window sill is 3.5 mm lower relative to the cat.
  - The 1 kg cell stays at the same height (6 mm shelf + 6 mm riser = the printed 2.5 mm shelf + 9.5 mm block).
