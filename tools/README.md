# tools/

Scripts that build the pictures, the PCB and the checks. The 3D model itself is [`../cat_feeder.py`](../cat_feeder.py):
run that first, because most of these read the STLs it writes to `output/`.

Run everything from the repo root with the project venv, for example `.venv\Scripts\python tools\render.py`.
The picture scripts render with three.js in headless Chrome (`C:\Program Files\Google\Chrome\Application\chrome.exe`).

## Main scripts

| Script | What it makes |
|---|---|
| `pcb_v9.py` | The controller PCB (rev D, 153 x 56 mm, single layer) as a KiCad board: `output/pcb_v9/cat_feeder_v9.kicad_pcb`. Run with KiCad's Python: `"C:\Program Files\KiCad\10.0\bin\python.exe" tools\pcb_v9.py` |
| `pcb_to_easyeda_std.py` | The same board as an EasyEDA Standard PCB file: `final_files/PCB_EASYEDA/cat_feeder_pcb_revD_EasyEDA_Std.json`. Run with KiCad's Python after `pcb_v9.py` |
| `sch_v9.py` | The matching schematic, linked to the board. Run after `pcb_v9.py`, with KiCad's Python |
| `render.py` | 6-view preview of the whole feeder: `output/preview.png` |
| `build_views.py` | Labelled build pictures: `docs/images/build_3d_materials.png`, `build_assembly_exploded.png` |
| `storyboard.py` | The six-step feeding story with the cat: `output/feeding_process.png` |
| `hero.py` | One angled picture of the cat eating: `output/hero_angled.png` |
| `electronics_map.py` | Where each electronic part goes: `docs/images/electronics_placement.png` |
| `overload_stop_view.py` | Close-up of a platform corner stop: `docs/images/overload_stop_closeup.png` |
| `load_cell_view.py` | How the load cells are screwed in: `docs/images/load_cell_mounting_3d.png` |
| `nfc_front_case.py` | The optional upright NFC reader case: `final_files/FINAL_3D_PRINT/nfc_front/`. `--check` tests gaps and meshes |
| `report_diagrams.py` | Block diagram, flowchart, wiring and sequence diagrams for the CSE360 report: `docs/images/report_*.png`, `wiring_diagram.png` |
| `cat_fit.py` | Poses the real cat model at the window and checks its head and neck clear every edge |

After `pcb_v9.py` and `sch_v9.py`, the Gerbers, PDFs and pictures in `output/pcb_v9/` are exported with
`kicad-cli` (see `output/pcb_v9/README.txt`). The print sheets for making the board by hand are in
[`../final_files/PCB_PRINT/`](../final_files/PCB_PRINT/).

## Small helpers (for checking bought-part models)

| Script | Use |
|---|---|
| `inspect_step.py <file.step>` | Size, solid count and hole sizes of a vendor STEP model |
| `board_info.py <file.step>` | Same, for circuit-board STEP models: largest solids and mounting holes |
| `solids.py <file.step>` | Lists every solid in a STEP file with its bounding box |
| `cat_look.py` | Front, side and top view of the cat model: `output/_cat_look.png` |
| `fbx_info.py <file.fbx>` | Size, bones and animations of an FBX model |
