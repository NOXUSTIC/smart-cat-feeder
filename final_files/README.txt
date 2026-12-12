SMART CAT FEEDER - FINAL BUILD FILES
====================================

selected 3d print/   18 STL files, print each once (Bambu Lab P2S, PLA, roughly 1.5 kg - an estimate, slice for the exact figure)
sheet cuts/          4 laser sheets of 600 x 400 mm (23.6 x 15.7 in each), 3 mm thick

Nothing is in both folders: the parts that are laser-cut are NOT in "selected 3d print".


SHEET CUTS (cut each sheet once)
  sheet_1_hopper_acrylic_600x400     hopper walls, funnel, neck, lid       3 mm clear cast acrylic
  sheet_2_hopper_acrylic_600x400     (the rest of the hopper and lid)      3 mm clear cast acrylic
  sheet_3_flat_parts_MDF_600x400     platform top (2 layers), front panel, load-cell risers   3 mm MDF
  sheet_4_flat_parts_MDF_600x400     bowl shelf (2 layers), electronics lid, collars          3 mm MDF
  DXF and SVG are the same drawing - send the one your laser shop asks for.
  Red = cut, blue = engrave (part labels).  Do NOT laser-cut PVC (it gives off chlorine gas).
  Assembly: HOPPER_assembly.txt (ignore its "1 x 900x600" line: these are the 600 x 400 sheets)
            FLAT_PARTS_assembly.txt


SELECTED 3D PRINT
  Cabinet       cabinet_lower, cabinet_upper, roof
  Food path     auger_tube, auger_screw, motor_cover, cable_duct, hopper_adapter
  Platform      platform_base_far, platform_base_near, platform_spacer
  Bowl          bowl_spacer, bowl_plate
  Electronics   nfc_holder, nfc_clips (2 clips), esp32_tray, esp32_clips (2 clips)
  Optional      expansion_plate (extra mounting plate for the side rails)

  Orientation: cabinet halves upright; auger tube on its flange with supports under the spout and riser;
  hopper_adapter upright, no supports.

  Replaced by laser parts (NOT printed): hopper, hopper_lid, front_panel_lower, front_panel_upper,
  electronics_lid, bowl_shelf, platform_top_far, platform_top_near.

Platform (step by step): platform_assembly_steps.png. Corner stops: overload_stop_closeup.png
  extra for the platform: 2x aluminium angle 20x20x2 x 288 mm, 4x M3 x 12 socket cap + 4x M3 washer
  (corner stops), 2.5 mm hex key.
Screws for the MDF parts differ from the printed ones - see FLAT_PARTS_assembly.txt
(for example the NFC holder uses M3 x 16 + nut through the MDF shelf).
