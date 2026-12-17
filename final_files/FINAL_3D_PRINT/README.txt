SMART CAT FEEDER - FINAL 3D PRINT SET (everything printed, no laser cutting)
==========================================================================

Food-box version (no hopper), distance sensor centred. Every part fits a 200 x 200 x 200 mm bed,
and each STL is already turned the way it should lie on the bed. Print each file once.

STILL TO PRINT (10 files, in this folder)
  Platform     platform_base_far, platform_base_near, platform_top_far, platform_top_near (walking face
               down, ribs up), platform_spacer
  Bowl         bowl_shelf, bowl_spacer, bowl_plate
  Electronics  electronics_lid_left, electronics_lid_right (flat side down). The one-piece lid in
               already_printed/ doesn't fit past the bowl-shelf rails: print these two halves, or cut the
               old lid in two (docs/images/electronics_lid_cut_option_b.png). See PART_NOTES.txt.

already_printed/   done, kept for reference (12 parts, 14 files):
                   cabinet_lower, cabinet_upper, auger_tube, auger_screw (M3 clearance holes 3.0 mm - see
                   SCREW HOLES below)
                   roof, front_panel_lower, front_panel_upper, electronics_lid, motor_cover, cable_duct,
                   nfc_holder, nfc_clips (3.4 mm holes). electronics_lid is the one-piece lid that doesn't fit
                   (see above).
                   roof.3mf, cable_duct.3mf (Bambu Studio projects)
                   nfc_holder is the 7.1 mm tall version for the real PN532 board (2026-12-17). A holder
                   printed before then is 5 mm tall: the mode switch hits the shelf, so print it again.
optional/expansion_plate.stl        only if you add parts to the side rails later
PART_NOTES.txt     what each part is, sizes, food box, PCB mounting

Settings: PLA, 0.2 mm layers, 3 walls, 15-20 % gyroid infill.
4 walls and 25 % infill for auger_tube, auger_screw and all four platform parts (screws must grip).
If a part looks unstable on the bed (cable_duct is tall and thin), use Bambu Studio's Auto-orient.

JOINTS
  Cabinet halves: 8x M3 x 16 from inside the upper half (see docs/images/cabinet_joint.png).
  Front panel halves: each half screws to the cabinet on its own (M3 x 10); no joint between them.
  Platform top halves and base halves: flanges under the seam, 4x M3 x 10 + nut each.
  Food box: 4x M3 x 10 + washers + nuts through the box floor and the roof (box is PP: don't glue).

SCREW HOLES (updated 2026-12-16)
  M3 clearance holes are 3.4 mm in every file in this folder and in the 8 later parts in already_printed/
  (were 3.0 mm, too tight once printed).
  M3 holes a screw threads into stay 2.6 mm - don't drill those.
  cabinet_lower, cabinet_upper, auger_tube and auger_screw still have 3.0 mm clearance holes: open them
  with a 3.2-3.5 mm drill by hand.
