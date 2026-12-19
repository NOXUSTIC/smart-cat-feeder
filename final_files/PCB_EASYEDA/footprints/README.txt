FOOTPRINTS DOWNLOADED FROM ONLINE (KiCad .kicad_mod format)
===========================================================

ESP32_DevKit_V1_30pin_DOIT.kicad_mod
    ESP32 DevKit V1 (DOIT), 30 pins: 2 x 15, 2.54 mm pitch, rows 25.4 mm apart.
    Source: https://github.com/syauqibilfaqih/ESP32-DevKit-V1-DOIT (ESP32_Footprints.pretty/ESP32_30pin.kicad_mod)
    Licence: MIT (LICENSE_ESP32_footprint_MIT.txt).

A4988_Pololu_Breakout-16_15.2x20.3mm.kicad_mod
    A4988 StepStick / Pololu carrier: 2 x 8, 2.54 mm pitch, rows 12.7 mm apart.
    Source: the official KiCad footprint library (Module.pretty), https://gitlab.com/kicad/libraries/kicad-footprints
    Licence: CC-BY-SA 4.0 with the KiCad library exception (free to use in your own boards).

Both match the footprints already on the rev D board (same pitch and row spacing). Differences:
  - Their holes are 0.8 mm. The rev D board uses 1.0 mm, which suits the female headers the modules plug
    into and is easier to drill by hand. Use 1.0 mm if you place these on a board.
  - The rev D board's ESP32 footprint also has the extra row for 0.9 in boards; this one does not
    (your ESP32 has 25.4 mm rows, so it is not needed).

EasyEDA Pro: File > Import > KiCad, pick the .kicad_mod file (or the folder) to add it to a library.
