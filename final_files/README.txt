SMART CAT FEEDER - BUILD FILES (start here)
===========================================

IN THIS FOLDER
  FINAL_3D_PRINT/      THE files to print. Every part, already turned the way it lies on the bed
                       (Bambu Lab P2S, PLA). Read FINAL_3D_PRINT/README.txt (settings, joints, screw holes)
                       and FINAL_3D_PRINT/PART_NOTES.txt (what each part is, food box, PCB mounting).
                         already_printed/   parts that are done
                         nfc_front/         optional upright NFC reader case in front of the bowl shelf, instead of
                                            nfc_holder + nfc_clips. Not test-printed yet. Needs 2x M3 x 8 pan head more
                         optional/          expansion_plate, only if you add parts to the side rails later
  PCB_PRINT/           Sheets for making the controller PCB by hand (toner transfer + ferric chloride).
                       Read PCB_PRINT/README.txt. Rev D (153 x 56 mm) is current; rev C files are kept.
                       Easiest: print "A4 copper + silkscreen mirrored 153x56 rev D (2 of each).pdf" at 100 %.
  Smart_Cat_Feeder_Team_Checklist_and_Costs.xlsx
                       tab Feeder: team checklist, print-done checklist, print weights + cost,
                                   electronics invoice (BOT-INV-26130743)
                       tab Screws: every joint's screw, its holes, and a shopping list
  Screw_List.pdf       every screw and where it goes
  Screw_List_final.pdf the short list to give to a screw shop

EVERYTHING ELSE (one copy each, elsewhere in the repo)
  Wiring               ../docs/WIRING.md, ../docs/images/wiring_diagram.png,
                       ../docs/images/electronics_bay_wiring.png (bay layout under the lid)
  Assembly pictures    ../docs/images/  (food box, cabinet joint, split parts, lid fixing, overload stops)
  Parts to buy         ../docs/BOM_RoboticsBD.md, ../docs/Cat_Feeder_Components_To_Buy.docx
  Invoice              ../docs/purchases/BOT-INV-26130743.pdf
  Reports              ../docs/  (CSE360 report, build documentation, component lists; see ../docs/README.md)
  Controller PCB       PCB_PRINT/ (print sheets); ../output/pcb_v9/ (KiCad project, Gerbers, schematic.pdf)
  Motor current        ../docs/WIRING.md, A4988 section (Vref 0.64 V = 0.8 A with R100 sense resistors)
  Firmware             ../firmware/

Food storage: a 1 L PP food box screwed onto the roof (4x M3 x 10 + washers + nuts). There is no hopper.
Platform extras: 4x M3 x 12 socket cap + 4x M3 washer (corner stops),
2.5 mm hex key.
