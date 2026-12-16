SMART CAT FEEDER - BUILD FILES (start here)
===========================================

IN THIS FOLDER
  FINAL_3D_PRINT/      THE files to print. Every part, already turned the way it lies on the bed
                       (Bambu Lab P2S, PLA). Read FINAL_3D_PRINT/README.txt (settings, joints, screw holes)
                       and FINAL_3D_PRINT/PART_NOTES.txt (what each part is, food box, PCB mounting).
                         already_printed/   parts that are done
                         optional/          expansion_plate, only if you add parts to the side rails later
  Smart_Cat_Feeder_Team_Checklist_and_Costs.xlsx
                       tab Feeder: team checklist, print-done checklist, print weights + cost,
                                   electronics invoice (BOT-INV-26130743)
                       tab Screws: every joint's screw, its holes, and a shopping list

EVERYTHING ELSE (one copy each, elsewhere in the repo)
  Wiring               ../docs/WIRING.md, ../docs/images/wiring_diagram.png,
                       ../docs/images/electronics_bay_wiring.png (bay layout under the lid)
  Assembly pictures    ../docs/images/  (food box, cabinet joint, split parts, lid fixing, platform steps,
                       overload stops)
  Parts to buy         ../docs/BOM_RoboticsBD.md, ../docs/Cat_Feeder_Components_To_Buy.docx
  Invoice              ../docs/purchases/BOT-INV-26130743.pdf
  Reports              ../docs/  (CSE360 report, build documentation, component lists)
  Controller PCB       ../output/pcb_v9/  (KiCad project, gerbers, toner_transfer_B_Cu_1to1.pdf, schematic.pdf)
  Firmware             ../firmware/
  Laser-cut flat parts ../output/laser_panels/  OPTIONAL: front panel, electronics lid, bowl shelf, platform top
                       in 3 mm MDF instead of printed. Do NOT laser-cut PVC (it gives off chlorine gas).
  PVC flat-pack design ../output/flatpack_v9/  a separate alternative design, not needed for the printed build

Food storage: a 1 L PP food box screwed onto the roof (4x M3 x 10 + washers + nuts). There is no hopper.
Platform extras: 2x aluminium angle 20x20x2 x 288 mm, 4x M3 x 12 socket cap + 4x M3 washer (corner stops),
2.5 mm hex key.

Note: the Word reports in docs/ still describe the old hopper; the food box replaced it.
