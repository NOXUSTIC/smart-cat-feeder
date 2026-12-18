# Bill of materials: RoboticsBD (store.roboticsbd.com)

Prices in BDT, as listed on 6 Dec 2026. Check the price and stock at checkout. Pin-outs and wiring are in [WIRING.md](WIRING.md).
Rows marked ⚠ were read from a listing summary, not the product page. Open the link and check them before ordering.

## Electronics

| # | Part | RoboticsBD listing | Qty | Each | Total |
|---|---|---|---|---|---|
| 1 | Arduino Mega 2560 (master) | [Arduino Mega 2560 R3](https://store.roboticsbd.com/development-boards/9-arduino-mega-2560-r3-robotics-bangladesh.html) | 1 | 1,899 | 1,899 |
| 2 | ESP32 30-pin dev board (slave) | [ESP32 ESP-32S 30P NodeMCU Development Board](https://store.roboticsbd.com/development-boards/948-esp32-esp-32s-30p-nodemcu-development-board-wireless-wifi-robotics-bangladesh.html) | 1 | 480 | 480 |
| 3 | NFC reader, 13.56 MHz | [PN532 Original NFC RFID Module V3 Kit](https://store.roboticsbd.com/rfid-nfc/3576-pn532-original-nfc-rfid-read-write-module-v3-kit-robotics-bangladesh.html). The [clone](https://store.roboticsbd.com/arduino-shield/346-pn532-compatible-clone-nfc-rfid-read-write-module-v3-kit-robotics-bangladesh.html) costs ৳590, but its stock status is unclear. | 1 | 790 | 790 |
| 4a | NFC key tag (collar, 43.7 × 30.5 mm) | [13.56MHz RFID IC Key Tag](https://store.roboticsbd.com/rfid-nfc/2281-1356mhz-rfid-ic-key-tag-robotics-bangladesh.html) (FM1108, MIFARE-compatible). Last items in stock. | 1 per cat | 80 | 80 |
| 4b | NFC card, for testing | [MIFARE Classic 1K Card](https://store.roboticsbd.com/rfid-nfc/351-mifare-classic-1k-rfid-nfc-smart-card-1356mhz-printable-robotics-bangladesh.html) | 1 | 32 | 32 |
| 5 | ToF wake-up sensor | [GY-VL53L0XV2 VL53L0X Time-of-Flight Module](https://store.roboticsbd.com/sensors/554-gy-vl53l0xv2v-vl53l0x-time-of-flight-distance-sensor-breakout-module-robotics-bangladesh.html) | 1 | 450 | 450 |
| 6 | Platform load cell, 10 kg | [Weighing Load Cell Sensor 10kg](https://store.roboticsbd.com/sensors/3113-weighing-load-cell-sensor-10kg-robotics-bangladesh.html) | 1 | 380 | 380 |
| 7 | Bowl load cell, 1 kg | [Digital Electronic Weighing Sensor 1 Kg](https://store.roboticsbd.com/sensors/551-digital-electronic-weighing-sensor-scale-1-kg-robotics-bangladesh.html) | 1 | 275 | 275 |
| 8 | Load cell amplifier | [HX711 24 Bit Load Cell Amplifier](https://store.roboticsbd.com/robotics-parts/344-weighing-sensor-24-bit-load-cell-amplifier-hx711-robotics-bangladesh.html) | 2 | 130 | 260 |
| 9 | Auger stepper motor | [Nema 17 Stepper Motor 17HS4401S](https://store.roboticsbd.com/motor/1390-nema-17-stepper-motor-17hs4401s-robotics-bangladesh.html) | 1 | 1,390 | 1,390 |
| 10 | Stepper driver | [A4988 StepStick Driver Module](https://store.roboticsbd.com/3d-printer/435-a4988-stepstick-stepper-motor-driver-module-robotics-bangladesh.html) | 1 | 166 | 166 |
| 11 | 12 V → 5 V buck converter, fixed 5 V (one each for the ESP32, the Mega and the devices) | [Mini MP1584EN DC-DC Buck 5V Step Down Module](https://store.roboticsbd.com/arduino-shield/1769-mini-mp1584en-dc-dc-buck-5v-step-down-module-robotics-bangladesh.html). Buy the **fixed 5 V** version, not the adjustable one. | 3 | 95 | 285 |
| 12 | OLED display | [0.96" I2C OLED Display White (SSD1306)](https://store.roboticsbd.com/arduino-shield/1328-096-inch-i2c-oled-display-white-robotics-bangladesh.html) | 1 | 395 | 395 |
| | | | | **Subtotal** | **6,882** |

## Power and small parts

| # | Part | RoboticsBD listing | Qty | Each | Total |
|---|---|---|---|---|---|
| 13 | 12 V 2 A adapter ⚠ | [Actiontec 12V 2A AC Adapter](https://store.roboticsbd.com/power-module-adapter/494-actiontec-genuine-12v-2a-ac-adapter-std-12020u1-robotics-bangladesh.html). Check the plug is 5.5 × 2.1 mm. | 1 | 650 | 650 |
| 14 | DC jack, panel mount | [DC Jack Socket 2.1×5.5mm Panel Mount](https://store.roboticsbd.com/components/4587-dc-jack-socket-2155mm-panel-mount-robotics-bangladesh.html) | 1 | 10 | 10 |
| 15 | Power switch | [Rocker Switch KCD1-101 2pin](https://store.roboticsbd.com/electronic-switches/994-rocker-switch-onoff-kcd1-101-2pin-robotics-bangladesh.html) | 1 | 18 | 18 |
| 16 | 100 µF 25 V capacitor (A4988 VMOT) | [100uF 25V Electrolytic](https://store.roboticsbd.com/capacitor/843-capacitor-25v-100uf-robotics-bangladesh.html) | 2 | 5 | 10 |
| 17 | 2.2 kΩ resistors (serial-link divider) ⚠ | [2.2K Ohm 1/4w, pack of 10](https://store.roboticsbd.com/resistor/362-22k-ohm-film-resistor-pack-of-10-robotics-bangladesh.html) | 1 | 15 | 15 |
| | | | | **Subtotal** | **703** |

No fixed 1 kΩ resistor was found, so build the divider from 2.2 kΩ resistors only. The ratio is the same as 1 kΩ / 2 kΩ:
Mega TX1 → **2.2 kΩ** → ESP32 GPIO16 → **2.2 kΩ + 2.2 kΩ in series** → GND, which gives 3.3 V.

## Screws and wiring

| # | Part | RoboticsBD listing | Qty | Each | Total |
|---|---|---|---|---|---|
| 18 | M3 × 16 screws (cabinet joint, platform flanges) | [M3x16 Flat head, pack of 5](https://store.roboticsbd.com/tools-accessories/1790-m3x16-flat-head-screw-pack-of-5-robotics-bangladesh.html) | 4 packs | 18 | 72 |
| 18b | M3 × 12 screws (spares; the NFC holder now takes 2 × M3 × 16 from row 18) | [M3x12 Round head, pack of 5](https://store.roboticsbd.com/tools-accessories/1997-m3x12-round-head-screw-pack-of-5-robotics-bangladesh.html) | 1 pack | 11 | 11 |
| 19 | M3 × 8 screws (controller PCB, HX711 boards, clamps) | [M3x8 Round head, pack of 5](https://store.roboticsbd.com/tools-accessories/2011-m3x8-round-head-screw-pack-of-5-robotics-bangladesh.html) | 6 packs | 10 | 60 |
| 20 | M3 nuts ⚠ check the pack size | [M3 Hex Nylon Self Locking Nut](https://store.roboticsbd.com/tools-accessories/2698-m3-hex-nylon-self-locking-nut-robotics-bangladesh.html). The plain steel [M3 Nut pack of 5](https://store.roboticsbd.com/tools-accessories/1800-m3-nut-flat-head-screw-pack-of-5-robotics-bangladesh.html) was out of stock. | 10 | 12 | 120 |
| 21 | Dupont jumper wires (M-F and F-F) | [Jumper Wire 40 Pcs Set 20cm](https://store.roboticsbd.com/robotics-parts/31-jumper-wire-40-pcs-set-20cm-robotics-bangladesh.html) | 2 sets | 99 | 198 |
| 22a | Screw terminals for the controller PCB power edge ⚠ | [2 Pin 5.0mm Screw PCB Terminal Block](https://store.roboticsbd.com/tools-accessories/1184-2-pin-pitch-50mm-straight-pin-screw-pcb-terminal-block-connector-robotics-bangladesh.html). Get the 5.08 mm pitch. | 6 | 10 | 60 |
| 22b | Female headers (ESP32 2 × 15, A4988 2 × 8) ⚠ | [1×40 Female Pin Header, straight](https://store.roboticsbd.com/connector/4297-single-row-40pin-254mm-round-female-sip-socket-pin-header-robotics-bangladesh.html). Cut to length. | 2 | 15 | 30 |
| 22c | Male headers (signal rows on the PCB) ⚠ | [Male Pin Header 1×40, straight](https://store.roboticsbd.com/107-connector) | 1 | 10 | 10 |
| 23 | Plug-in connectors for the motor and load cells (optional) | [JST XH 2.54 4-Pin Connector Set](https://store.roboticsbd.com/connector/1941-jst-xh-254-4-pin-connector-set-robotics-bangladesh.html) | 2 | 70 | 140 |
| | | | | **Subtotal** | **701** |

The standoffs for the Mega, the controller PCB and the HX711 boards are printed into `cabinet_lower`, so no brass standoffs are needed. The three MP1584 modules stick to the floor with foam tape. Most A4988 modules come with a stick-on heatsink. If yours doesn't, buy one.

## Filament

| # | Part | RoboticsBD listing | Qty | Each | Total |
|---|---|---|---|---|---|
| 24 | PLA 1.75 mm, 1 kg | [Sunlu PLA+ 1kg](https://store.roboticsbd.com/3d-printer/2107-sunlu-pla-3d-printer-filament-175mm-1kg-roll-robotics-bangladesh.html) | 2 (estimate) | 3,050 | 6,100 |

The hopper alone is about 430 g, so plan on 2 rolls. Slice every part in Bambu Studio for an exact figure.
If you build the sheet hopper instead, it needs only one roll.

## Total

| | BDT |
|---|---|
| Electronics | 6,882 |
| Power and small parts | 703 |
| Screws and wiring | 701 |
| **Without filament** | **8,286** |
| Filament (2 rolls) | 6,100 |
| **Everything** | **14,386** |

Delivery is extra.

## Not found at RoboticsBD: buy elsewhere

- **GX16-5 aviation connector pair**: the plug-in connector for the platform load cell. It's optional: you can wire the cell straight through the hole instead. Available from electronics markets, for example Patuatuli or Stadium Market.
- **A lighter collar tag (optional)**: a 25 mm NTAG213/215 **coin** tag, waterproof epoxy or PVC, from Daraz or a local NFC seller. It is smaller and lighter on a cat's collar than the 44 mm key tag. Any 13.56 MHz ISO 14443A tag works. 125 kHz (EM4100) tags do **not**.
- **The controller PCB itself (153 × 56 mm, single-sided)**: etch it at home from the toner-transfer PDF in `output/pcb_v9/`, or send the Gerbers to a local PCB shop. For home etching you need a single-sided copper-clad board of at least 153 × 56 mm (one 160 × 100 mm board is plenty), ferric chloride and a 1 mm drill.
- **Hookup wire and heat-shrink** for the 12 V and motor wiring (22 AWG is fine).

## Before you order, check these

- **ESP32 width**: the PCB sockets are for the DOIT DevKit V1 (30 pins, header rows 25.4 mm apart). Some 30-pin clones use a narrower spacing and won't fit. Measure yours before soldering the female headers.
- **MP1584EN output**: measure each module's output before connecting anything (4.9–5.1 V).
- **NEMA 17**: the 17HS4401S is rated 1.7 A. Set the A4988 to about 0.8–1.0 A (see WIRING.md). That is plenty for the auger and keeps the motor cool.
- **OLED**: buy the white SSD1306 version. The blue listing uses an SH1106 chip, which the firmware doesn't support.
