SMART CAT FEEDER - CONTROLLER PCB FOR EASYEDA (rev D, 153 x 56 mm, single layer)
================================================================================

The board was designed in KiCad 10 (source: ../../output/pcb_v9). EasyEDA cannot open KiCad 10 files
directly, so this folder has these versions.

EASYEDA STANDARD
0. cat_feeder_pcb_revD_EasyEDA_Std.json   <- for EasyEDA Standard (PCB only, no schematic)
     Made by ../../tools/pcb_to_easyeda_std.py from the KiCad board.
     EasyEDA Std, way A:  File > Open > EasyEDA... and pick the .json, then Save.
     EasyEDA Std, way B (if A says "decompress failed"):  File > New > PCB, then File > EasyEDA File Source...,
                          select all the text there, paste in the whole .json (open it in Notepad, Ctrl+A, Ctrl+C),
                          press Apply, then Save.
     Contains: outline, 26 footprints with their 126 pads/holes and nets, 106 tracks + 48 curved corners on
     the BOTTOM layer, silkscreen (text drawn as lines), and the GND copper area outline.
     After opening: press Shift+B to fill the GND copper area, then Design > Design Rule Check.

EASYEDA PRO (options 1-3)

1. cat_feeder_pcb_revD_for_EasyEDA_(KiCad8).zip   <- try this first
     The same board and schematic, labelled as KiCad 8 files so EasyEDA's KiCad importer accepts them.
     EasyEDA Pro:  File > Import > KiCad...  > pick this zip (or the unzipped .kicad_pcb / .kicad_sch)
                   > import as a new project.
     After import, check:
       - Board outline 153 x 56 mm, 4 mounting holes 3.2 mm, 135 x 50 mm apart.
       - All copper on the BOTTOM layer. The curved track corners may come in as short straight pieces.
       - Re-pour the ground copper area (EasyEDA: Tools > Copper Area > Rebuild all, or Shift+B).
       - Run DRC. Clearance: 0.65 mm minimum between copper, 0.8 mm to the ground pour.

2. cat_feeder_pcb_revD_KiCad10_project.zip
     The original KiCad 10 project with its footprint and symbol libraries. Use it if option 1 fails
     with a newer EasyEDA version that reads KiCad 10, or to open the board in KiCad 10 itself.

3. cat_feeder_pcb_revD_gerbers.zip
     Manufacturing files (B.Cu, B.Mask, F.Silkscreen, Edge.Cuts, drill). Not editable, but enough to
     view the board or order it: EasyEDA Pro File > Import > Gerber, or upload the zip straight to
     JLCPCB / any PCB maker as a 1-layer board, 1.6 mm, 1 oz copper.

Making the board by hand instead: see ../PCB_PRINT/.
