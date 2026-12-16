SMART CAT FEEDER - FINAL BUILD FILES
====================================

FINAL_3D_PRINT/      THE files to print. Every part, already turned the way it lies on the bed (Bambu Lab P2S, PLA).
                     Read FINAL_3D_PRINT/README.txt for settings and joints.
                     already_printed/   parts that are done
                     optional/          expansion_plate, only if you add parts to the side rails later

Smart_Cat_Feeder_Team_Checklist_and_Costs.xlsx   team checklist, print-done checklist, print weights + cost,
                                                 electronics invoice (BOT-INV-26130743)

sheet cuts/          OPTIONAL. Only if you want some flat parts laser-cut in 3 mm MDF instead of printed
                     (front panel, electronics lid, bowl shelf, platform top). Not needed if you print everything.
                     2 sheets of 600 x 400 mm. Assembly: FLAT_PARTS_assembly.txt
                     Do NOT laser-cut PVC (it gives off chlorine gas).

Food storage: a 1 L PP food box screwed onto the roof (4x M3 x 10 + washers + nuts). There is no hopper any more.

Platform (step by step): platform_assembly_steps.png. Corner stops: overload_stop_closeup.png
  extra for the platform: 2x aluminium angle 20x20x2 x 288 mm, 4x M3 x 12 socket cap + 4x M3 washer
  (corner stops), 2.5 mm hex key.

Wiring: wiring_diagram.png (and ../output/electronics_bay_wiring.png for the bay layout under the lid).

Other folders
  v9_PCB_single_layer/   the controller PCB (gerbers, toner-transfer print, schematic)
  v9_flatpack_PVC_CNC/   a separate alternative design: CNC-cut PVC cabinet. Not needed for the printed build.

Note: the Word reports in this folder still describe the old hopper; the food box replaced it.
