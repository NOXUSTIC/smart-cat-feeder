LASER-CUT FILES (v8, current)
=============================

HOPPER + LID (top-level folders below)
--------------------------------------

Material: 3 mm clear cast acrylic (designed for it) or 3 mm MDF / plywood.
Do NOT laser-cut PVC: it gives off chlorine gas (hydrochloric acid), which is harmful to breathe
and corrodes the laser.

Pick ONE option. Both cut the complete hopper AND the lid:

  option_A_two_600x400/   2 sheets of 600 x 400 mm   (23.6 x 15.7 in each, 744 sq in total)
  option_B_one_900x600/   1 sheet  of 900 x 600 mm   (35.4 x 23.6 in, 837 sq in)

  lid_only/               only if you need a new lid: 420 x 230 mm sheet (or a 600 x 400 layout)

Each layout comes as DXF and SVG (same drawing): send whichever your laser shop asks for.
Red = cut, blue = engrave (part labels). Kerf compensation is 0.12 mm.

Also needed:
  hopper_adapter.stl   print 1 (PETG or PLA). It sits in the roof slot and holds the hopper's neck.

Assembly steps and the parts list are in HOPPER_README.txt.

flat_parts_MDF/   (3 mm MDF or plywood) front panel, electronics lid, bowl shelf, platform top.
                  2 sheets of 600 x 400 mm or 1 of 900 x 600 mm. These REPLACE 6 printed parts:
                  front_panel_lower, front_panel_upper, electronics_lid, bowl_shelf,
                  platform_top_far, platform_top_near. Glue, screws and sealing: flat_parts_MDF/README.txt.

Not included: the laser-cut CABINET (output/laser) is still the old v7 design and does not
match the current printed cabinet (Mega + ESP32 bay, NFC reader). Print the cabinet from
print_files/ instead.
