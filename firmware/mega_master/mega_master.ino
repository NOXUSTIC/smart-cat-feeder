/*
  Smart Cat Feeder - Arduino Mega 2560 (MASTER)
  =============================================
  Runs the feeder on its own: wakes on the VL53L0X, reads the cat's NFC collar tag (PN532), weighs the
  cat (10 kg cell) and saves the weight, looks up the grams per day for that weight, turns the auger until the
  bowl scale (1 kg cell) shows a third of it, then measures how much the cat ate. A tag it has never seen is
  added by itself once the cat has been weighed. Cats, today's meals and calibration live in EEPROM, so it works
  without the ESP32. The ESP32 (slave) adds WiFi: a web page, the daily log and the clock.

  Pins: see docs/WIRING.md.  Board: "Arduino Mega or Mega 2560".
  Libraries: VL53L0X by Pololu, Adafruit PN532, Adafruit SSD1306 + Adafruit GFX (all in the Library Manager).

  Link to the ESP32: Serial1 (TX1 18 -> divider -> ESP32 GPIO16, RX1 19 <- ESP32 GPIO17), 115200 baud.
  Every message the Mega sends is one JSON object per line, e.g. {"t":"fed","tag":"04A1B2C3D4E580",...}.
  Commands are plain text lines, accepted from the ESP32 and from the USB serial monitor (115200):
    PING | STATUS | CATS | FEED <g> | TARE BOWL | TARE PLAT | CAL BOWL <g> | CAL PLAT <g>
    SETCAT <tag> <name> <overweight_above_kg_x10> | DELCAT <tag> | DAY <day> <sec_of_day> | NET <address>

  Feeding amounts are guidelines only, not veterinary advice: set each cat's numbers with your vet.
*/
#include <Wire.h>
#include <EEPROM.h>
#include <limits.h>
#include <VL53L0X.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_PN532.h>

// ------------------------------------------------------------------ pins
const uint8_t PIN_HX_PLAT_DT = 22, PIN_HX_PLAT_SCK = 23;   // HX711 for the 10 kg platform cell
const uint8_t PIN_HX_BOWL_DT = 24, PIN_HX_BOWL_SCK = 25;   // HX711 for the 1 kg bowl cell
const uint8_t PIN_STEP = 26, PIN_DIR = 27, PIN_EN = 28;    // A4988 (EN is active LOW)
const uint8_t PIN_TOF_XSHUT = 29;                          // VL53L0X XSHUT (optional, HIGH = on)
#define ESP Serial1                                        // 18 TX1 / 19 RX1
#define NFC_SER Serial2                                    // PN532 in HSU mode: 16 TX2 -> RXD, 17 RX2 <- TXD
const uint8_t PIN_NFC_RST = 30;                            // PN532 RSTPDN (optional, most boards don't break it out)

// ------------------------------------------------------------------ tuning
const uint16_t WAKE_MM = 400;            // something closer than this in front of the window wakes the feeder
const uint16_t LEAVE_MM = 550;           // farther than this = the cat has left
const uint32_t TAG_WAIT_MS = 15000;      // how long to wait for a tag after waking
const uint32_t LEFT_CONFIRM_MS = 4000;   // the cat must be away this long to end a session
const int STEPS_PER_REV = 200 * 8;       // NEMA 17 at 1/8 microstep (MS1 + MS2 HIGH)
const unsigned STEP_US = 600;            // cruise step period (about 62 rpm)
const bool AUGER_INVERT = false;         // flip if the auger turns the wrong way
const float BOWL_TOL_G = 1.5;            // stop when within this of the target
const uint8_t MAX_CHUNKS = 80;           // half turns per meal before giving up
const uint8_t NO_GAIN_CHUNKS = 4;        // half turns with no weight gain = jam or empty food box
const uint8_t MAX_JAMS = 3;
const uint32_t WEIGH_MS = 3000;          // longest wait for a steady weight after the tag was touched
const float CAT_MIN_KG = 0.8, CAT_MAX_KG = 12.0;
const float PORTION_MAX_G = 40.0;        // hard cap per serving, also for "Feed now"

// ------------------------------------------------------------------ feeding plan
const uint8_t TABLE_N = 6;                                        // grams per day for a 1, 2 ... 6 kg cat
const float DAILY_G[TABLE_N] = {13, 21, 29, 36, 42, 48};          // in between is interpolated
const uint8_t OVER_KG10 = 60;            // heavier than this (kg x10) = overweight; can be set per cat
const float AVG_DAILY_G = 36;            // an overweight cat gets the amount of an average (4 kg) cat
const uint8_t MEALS = 3;
const uint8_t MEAL_HOUR[MEALS] = {7, 13, 19};   // each meal can be collected from this hour until midnight
const uint32_t MEAL_GAP_MS = 2UL * 3600000UL;   // at least this long between two meals (a missed one is caught up)
const uint32_t NOCLOCK_GAP_MS = 5UL * 3600000UL;   // the same while the clock isn't known (no WiFi)

// ------------------------------------------------------------------ HX711 (bit-banged, channel A, gain 128)
struct Hx711 {
  uint8_t dt, sck;
  long offset;
  float scale;                           // counts per gram
  float lastG; uint32_t lastMs;          // newest background reading, see poll()
  void begin() { pinMode(sck, OUTPUT); digitalWrite(sck, LOW); pinMode(dt, INPUT); }
  long readRaw() {
    uint32_t t0 = millis();
    while (digitalRead(dt) == HIGH) { if (millis() - t0 > 200) return LONG_MIN; }
    long v = 0;
    for (uint8_t i = 0; i < 25; i++) {     // 24 bits, then the 25th pulse: A, gain 128
      noInterrupts();                      // only the HIGH pulse must be short; serial bytes get in between
      digitalWrite(sck, HIGH); delayMicroseconds(1);
      if (i < 24) v = (v << 1) | digitalRead(dt);
      digitalWrite(sck, LOW);
      interrupts();
      delayMicroseconds(1);
    }
    if (v & 0x800000L) v |= 0xFF000000L;
    return v;
  }
  long readAvg(uint8_t n) {
    long s = 0; uint8_t k = 0;
    for (uint8_t i = 0; i < n; i++) { long r = readRaw(); if (r != LONG_MIN) { s += r; k++; } }
    return k ? s / k : LONG_MIN;
  }
  float grams(uint8_t n = 4) { long r = readAvg(n); return r == LONG_MIN ? NAN : (r - offset) / scale; }
  bool poll() {                          // takes a reading only if one is ready (10 a second): never waits
    if (digitalRead(dt) == HIGH) return false;
    long r = readRaw();
    if (r == LONG_MIN) return false;
    lastG = (r - offset) / scale; lastMs = millis();
    return true;
  }
  float live() { return lastMs && millis() - lastMs < 1000 ? lastG : grams(2); }
  bool tare(uint8_t n = 16) { long r = readAvg(n); if (r == LONG_MIN) return false; offset = r; return true; }
};
Hx711 plat = {PIN_HX_PLAT_DT, PIN_HX_PLAT_SCK, 0, 21.0, 0, 0};    // default scales: CALIBRATE (CAL PLAT / CAL BOWL)
Hx711 bowl = {PIN_HX_BOWL_DT, PIN_HX_BOWL_SCK, 0, 420.0, 0, 0};

// ------------------------------------------------------------------ EEPROM: calibration + cat profiles
const uint16_t EE_MAGIC = 0xCAFA;     // changed with the cat format: old cats are dropped, the calibration is kept
const uint16_t EE_MAGIC_OLD = 0xCAF9;
const uint8_t MAX_CATS = 8;
struct Cat {
  char tag[15];          // NFC UID in hex: 8 chars (4-byte UID) or 14 (7-byte, NTAG), "" = empty slot
  char name[13];
  uint8_t overKg10;      // overweight above this, kg x10
  uint8_t mealsToday;    // meals served today
  uint16_t fedToday10;   // grams served today, x10
  uint16_t lastKg10;     // last good weight, kg x10 (used if the cat won't stand still)
};
struct Store {
  uint16_t magic;
  float platScale, bowlScale;
  long platOffset, bowlOffset;
  long day;              // the day that mealsToday / fedToday10 belong to
  Cat cats[MAX_CATS];
} store;

struct CatRun { uint32_t lastFeedMs; bool everFed; };
CatRun runs[MAX_CATS];

float dailyForKg(float kg) {             // grams per day from the table
  if (kg <= 1) return DAILY_G[0];
  if (kg >= TABLE_N) return DAILY_G[TABLE_N - 1];
  uint8_t i = (uint8_t)kg;               // 1..5
  return DAILY_G[i - 1] + (DAILY_G[i] - DAILY_G[i - 1]) * (kg - i);
}
bool overweight(const Cat &c) { return c.lastKg10 > c.overKg10; }
float dailyFor(const Cat &c) {
  if (!c.lastKg10) return 0;
  return overweight(c) ? AVG_DAILY_G : dailyForKg(c.lastKg10 / 10.0);
}

void saveStore() {
  store.platScale = plat.scale; store.bowlScale = bowl.scale;
  store.platOffset = plat.offset; store.bowlOffset = bowl.offset;
  EEPROM.put(0, store);
}
void loadStore() {
  EEPROM.get(0, store);
  if (store.magic != EE_MAGIC) {
    if (store.magic == EE_MAGIC_OLD) { plat.scale = store.platScale; bowl.scale = store.bowlScale; }
    memset(&store, 0, sizeof(store));
    store.magic = EE_MAGIC;
    store.platScale = plat.scale; store.bowlScale = bowl.scale;
    EEPROM.put(0, store);
  }
  plat.scale = store.platScale; bowl.scale = store.bowlScale;
}
int findCat(const char *tag) {
  for (uint8_t i = 0; i < MAX_CATS; i++) if (store.cats[i].tag[0] && strcmp(store.cats[i].tag, tag) == 0) return i;
  return -1;
}

// ------------------------------------------------------------------ clock (day number from the ESP32)
long dayBase = -1; uint32_t secBase = 0, clockSetMs = 0;
bool fedNoClock = false;                 // served something before the clock was known
long today() {
  if (dayBase < 0) return store.day;     // no clock yet: still the day saved in EEPROM
  return dayBase + (long)((secBase + (millis() - clockSetMs) / 1000UL) / 86400UL);
}
int hourNow() {                          // 0..23, or -1 without a clock
  if (dayBase < 0) return -1;
  return (int)(((secBase + (millis() - clockSetMs) / 1000UL) % 86400UL) / 3600UL);
}
uint32_t noClockDayMs = 0;
void rollDay() {
  long d = today();
  bool newDay = d != store.day;
  if (dayBase < 0) {                     // never had a clock: a "day" is 24 h of running
    if (millis() - noClockDayMs < 86400000UL) return;
    noClockDayMs = millis(); newDay = true;
  }
  if (!newDay) { if (dayBase >= 0) fedNoClock = false; return; }
  if (!fedNoClock || dayBase < 0) for (uint8_t i = 0; i < MAX_CATS; i++) { store.cats[i].mealsToday = 0; store.cats[i].fedToday10 = 0; }
  fedNoClock = false;                    // what was served just before the clock came counts for today
  store.day = d;
  saveStore();
}

// ------------------------------------------------------------------ outputs: JSON lines + OLED
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
bool haveOled = false;
VL53L0X tof;
bool haveTof = false;
Adafruit_PN532 nfc(PIN_NFC_RST, &NFC_SER);
bool haveNfc = false;

void out(const __FlashStringHelper *s) { ESP.print(s); Serial.print(s); }
void out(const char *s) { ESP.print(s); Serial.print(s); }
void out(float v, uint8_t d = 1) { if (isnan(v)) { out(F("null")); return; } ESP.print(v, d); Serial.print(v, d); }
void out(long v) { ESP.print(v); Serial.print(v); }
void endl() { ESP.print('\n'); Serial.print('\n'); }
void kv(const __FlashStringHelper *k, const char *v, bool comma = true) {
  if (comma) out(F(","));
  out(F("\"")); out(k); out(F("\":\"")); out(v); out(F("\""));
}
void kn(const __FlashStringHelper *k, float v, uint8_t d = 1, bool comma = true) {
  if (comma) out(F(","));
  out(F("\"")); out(k); out(F("\":")); out(v, d);
}
void ev(const __FlashStringHelper *type) { out(F("{\"t\":\"")); out(type); out(F("\"")); }

// ------------------------------------------------------------------ OLED face: a little cat that shows its mood
// Layout: the cat's head on the left (x 0-42), the title and one line on the right (x 44+), a full-width line
// (or a progress bar while serving) along the bottom. uiTick() redraws about 7 times a second to animate it.
enum : uint8_t { M_SLEEP, M_LOOK, M_HAPPY, M_EAT, M_LOVE, M_SAD, M_HUH };
uint8_t uiMood = M_SLEEP;
char uiL1[16] = "", uiL2[22] = "", uiL3[24] = "";
float uiProg = -1;                       // 0..1 shows a progress bar instead of line 3
uint16_t uiFrame = 0;
float lastBowlG = 0;                     // last bowl reading, for the idle screen
uint32_t uiLastMs = 0;
const uint8_t CX = 20, CY = 30, HR = 16; // head centre and radius
const uint8_t HEART[] PROGMEM = {0x6C, 0xFE, 0xFE, 0x7C, 0x38, 0x10};   // 7 x 6

void drawEye(int8_t dx, uint8_t mood) {
  int16_t ex = CX + dx, ey = CY - 2;
  bool blink = (uiFrame % 23) == 0;
  switch (mood) {
    case M_SLEEP:                                         // closed, curved down
      oled.drawCircleHelper(ex, ey - 1, 3, 4 | 8, SSD1306_BLACK); break;
    case M_HAPPY:                                         // ^ ^
      oled.drawCircleHelper(ex, ey + 1, 3, 1 | 2, SSD1306_BLACK);
      oled.drawCircleHelper(ex, ey + 2, 3, 1 | 2, SSD1306_BLACK); break;
    case M_LOVE:                                          // beating heart eyes
      oled.drawBitmap(ex - 3, ey - 3 + (uiFrame & 1), HEART, 7, 6, SSD1306_BLACK); break;
    case M_SAD:
      oled.fillCircle(ex, ey + 1, 3, SSD1306_BLACK);
      oled.drawPixel(ex - 1, ey, SSD1306_WHITE);
      oled.drawLine(ex - 3, ey - 3 - (dx > 0 ? 2 : 0), ex + 3, ey - 3 - (dx < 0 ? 2 : 0), SSD1306_BLACK); break;
    default: {                                            // LOOK, EAT, HUH: open eyes that look around and blink
      if (blink) { oled.drawFastHLine(ex - 3, ey, 7, SSD1306_BLACK); break; }
      int8_t r = (mood == M_HUH && dx > 0) ? 2 : 3;
      int8_t look = 0, down = 0;
      if (mood == M_LOOK) { uint8_t p = (uiFrame / 8) % 4; look = p == 1 ? -1 : p == 3 ? 1 : 0; }
      if (mood == M_EAT) down = 1;
      oled.fillCircle(ex + look, ey + down, r, SSD1306_BLACK);
      oled.drawPixel(ex + look - 1, ey + down - 1, SSD1306_WHITE);   // shine
    }
  }
}

void drawCat(uint8_t mood) {
  // ears (one twitches now and then), head
  int8_t tw = (mood != M_SLEEP && (uiFrame % 31) < 2) ? 2 : 0;
  oled.fillTriangle(CX - 15, CY - 6, CX - 12, CY - 22 + tw, CX - 3, CY - 14, SSD1306_WHITE);
  oled.fillTriangle(CX + 15, CY - 6, CX + 12, CY - 22, CX + 3, CY - 14, SSD1306_WHITE);
  oled.fillCircle(CX, CY, HR, SSD1306_WHITE);
  oled.fillTriangle(CX - 12, CY - 10, CX - 11, CY - 17 + tw, CX - 7, CY - 13, SSD1306_BLACK);
  oled.fillTriangle(CX + 12, CY - 10, CX + 11, CY - 17, CX + 7, CY - 13, SSD1306_BLACK);
  drawEye(-6, mood); drawEye(6, mood);
  // nose, whiskers
  oled.fillTriangle(CX - 2, CY + 3, CX + 2, CY + 3, CX, CY + 5, SSD1306_BLACK);
  oled.drawLine(CX - 7, CY + 4, CX - 14, CY + 2, SSD1306_BLACK);
  oled.drawLine(CX - 7, CY + 6, CX - 14, CY + 7, SSD1306_BLACK);
  oled.drawLine(CX + 7, CY + 4, CX + 14, CY + 2, SSD1306_BLACK);
  oled.drawLine(CX + 7, CY + 6, CX + 14, CY + 7, SSD1306_BLACK);
  // mouth
  bool open = (mood == M_HAPPY) || (mood == M_EAT && (uiFrame & 2));
  if (mood == M_SAD) oled.drawCircleHelper(CX, CY + 10, 3, 1 | 2, SSD1306_BLACK);
  else if (open) oled.fillRoundRect(CX - 3, CY + 6, 7, 5, 2, SSD1306_BLACK);
  else { oled.drawCircleHelper(CX - 2, CY + 5, 2, 4 | 8, SSD1306_BLACK); oled.drawCircleHelper(CX + 2, CY + 5, 2, 4 | 8, SSD1306_BLACK); }
  // extras around the head
  oled.setTextSize(1); oled.setTextColor(SSD1306_WHITE);
  if (mood == M_SLEEP) {                                  // z z Z drifting up
    uint8_t k = (uiFrame / 4) % 4;
    if (k > 0) { oled.setCursor(35, 10); oled.print('z'); }
    if (k > 1) { oled.setCursor(39, 4); oled.print('z'); }
    if (k > 2) { oled.setCursor(43, 0); oled.print('Z'); }
  } else if (mood == M_SAD) {                             // a tear rolling down
    oled.fillCircle(CX - 8, CY + 2 + (uiFrame % 7), 1, SSD1306_BLACK);
  } else if (mood == M_HUH) {
    if (uiFrame & 4) { oled.setCursor(36, 2); oled.print('?'); }
  } else if (mood == M_LOVE) {                            // a small heart floating up
    oled.drawBitmap(34, 12 - (uiFrame % 10), HEART, 7, 6, SSD1306_WHITE);
  } else if (mood == M_HAPPY && (uiFrame & 2)) {          // sparkle
    oled.drawFastHLine(34, 6, 5, SSD1306_WHITE); oled.drawFastVLine(36, 4, 5, SSD1306_WHITE);
  }
}

void uiDraw() {
  if (!haveOled) return;
  oled.clearDisplay();
  drawCat(uiMood);
  oled.setTextColor(SSD1306_WHITE);
  uint8_t sz = strlen(uiL1) * 12 <= 84 ? 2 : 1;           // big title if it fits
  oled.setTextSize(sz); oled.setCursor(44, sz == 2 ? 12 : 16); oled.print(uiL1);
  oled.setTextSize(1); oled.setCursor(44, 34); oled.print(uiL2);
  oled.drawFastHLine(0, 50, 128, SSD1306_WHITE);
  if (uiProg >= 0) {                                      // food bar with a bouncing kibble
    uint8_t w = (uint8_t)(constrain(uiProg, 0.0f, 1.0f) * 100);
    oled.drawRoundRect(0, 54, 104, 9, 3, SSD1306_WHITE);
    oled.fillRoundRect(2, 56, w, 5, 2, SSD1306_WHITE);
    oled.fillCircle(116, 58 - (uiFrame & 1) * 2, 3, SSD1306_WHITE);
  } else {
    oled.setCursor((128 - 6 * (int)strlen(uiL3)) / 2 > 0 ? (128 - 6 * strlen(uiL3)) / 2 : 0, 54);
    oled.print(uiL3);
  }
  oled.display();
}

void screen(uint8_t mood, const char *l1, const char *l2 = "", const char *l3 = "") {
  uiMood = mood;
  strncpy(uiL1, l1, sizeof uiL1 - 1); strncpy(uiL2, l2, sizeof uiL2 - 1); strncpy(uiL3, l3, sizeof uiL3 - 1);
  uiProg = -1;
  uiDraw();
}

void uiTick() {                                           // call often: animates the face
  if (millis() - uiLastMs < 140) return;
  uiLastMs = millis(); uiFrame++;
  uiDraw();
}

// ------------------------------------------------------------------ sensors
uint16_t distMm = 8190;
uint16_t readDist() {
  if (!haveTof) return 8190;
  static uint32_t lastMs = 0;            // about 15 new readings a second; between them, keep the last one
  if (!(tof.readReg(VL53L0X::RESULT_INTERRUPT_STATUS) & 7)) return millis() - lastMs > 500 ? 8190 : distMm;
  lastMs = millis();
  uint16_t d = tof.readRangeContinuousMillimeters();
  if (tof.timeoutOccurred() || d == 0) return 8190;
  return d;
}

// PN532 (HSU): the reader searches for one ISO14443A tag (NTAG21x, MIFARE) by itself, without a break, and sends its
// answer the moment it finds one. We only look at what has arrived, so this never waits. Asked again every second.
bool nfcSearching = false;
uint32_t lastNfcMs = 0;
uint8_t nfcBuf[20], nfcN = 0;
bool readTag(char *tagOut) {
  if (!haveNfc) return false;
  if (!nfcSearching || millis() - lastNfcMs > 1000) {
    static const uint8_t STOP[] = {0x00, 0x00, 0xFF, 0x00, 0xFF, 0x00};            // drop the last search
    static const uint8_t FIND[] = {0x00, 0x00, 0xFF, 0x04, 0xFC, 0xD4, 0x4A, 0x01, 0x00, 0xE1, 0x00};
    NFC_SER.write(STOP, sizeof STOP); NFC_SER.flush(); delay(2);
    while (NFC_SER.available()) NFC_SER.read();
    NFC_SER.write(FIND, sizeof FIND);
    nfcSearching = true; lastNfcMs = millis(); nfcN = 0;
  }
  while (NFC_SER.available()) {                          // D5 4B count number sens(2) sel uidLen uid.. checksum
    uint8_t b = NFC_SER.read();
    if (nfcN == 1 && b != 0x4B) nfcN = 0;
    if (nfcN == 0 && b != 0xD5) continue;
    nfcBuf[nfcN++] = b;
    if (nfcN < 8) continue;
    uint8_t len = nfcBuf[7];
    if (nfcBuf[2] != 1 || (len != 4 && len != 7)) { nfcN = 0; continue; }
    if (nfcN < 9 + len) continue;
    uint8_t sum = 0;
    for (uint8_t i = 0; i < nfcN; i++) sum += nfcBuf[i];
    nfcN = 0;
    if (sum) continue;                                   // damaged on the wire
    static const char HX[] = "0123456789ABCDEF";
    for (uint8_t i = 0; i < len; i++) { tagOut[2 * i] = HX[nfcBuf[8 + i] >> 4]; tagOut[2 * i + 1] = HX[nfcBuf[8 + i] & 15]; }
    tagOut[2 * len] = 0;
    nfcSearching = false;
    return true;
  }
  return false;
}

// Receiver gain. 0x59 = 38 dB, 0x69 = 43 dB, 0x79 = 48 dB (the maximum, and what our reader uses by itself).
// RFConfiguration item 0x0A sets all 11 analog values for 106 kbps type A; the other 10 are what our reader reported.
const uint8_t NFC_GAIN = 0x79;
bool nfcSetGain() {
  uint8_t cmd[] = {0x32, 0x0A, NFC_GAIN, 0xF4, 0x3F, 0x11, 0x4D, 0x45, 0x61, 0x6F, 0x26, 0x62, 0x87};
  delay(20);
  while (NFC_SER.available()) NFC_SER.read();          // drop the tail of the last answer
  if (!nfc.sendCommandCheckAck(cmd, sizeof cmd, 200)) return false;
  uint8_t prev = 0; bool ok = false;                   // the answer holds D5 33 when the chip accepted it
  uint32_t t0 = millis();
  while (millis() - t0 < 30) if (NFC_SER.available()) { uint8_t b = NFC_SER.read(); if (prev == 0xD5 && b == 0x33) ok = true; prev = b; }
  return ok;
}

// The platform is weighed in the background all the time, so the weight is usually known before the tag is touched.
// Steady = 8 readings in a row (0.8 s) within 120 g, or 6 % for a heavier cat. Keeps the highest steady weight since
// the cat got on (a cat with two paws on the floor reads low) and forgets it when the platform is empty again.
const uint8_t W_N = 8;
float wWin[W_N], steadyG = NAN;
uint8_t wPos = 0, wFill = 0;
void trackPlat() {
  uint32_t before = plat.lastMs;
  if (!plat.poll()) return;
  if (plat.lastMs - before > 450) wFill = 0;               // readings were missed: start again
  if (plat.lastG < CAT_MIN_KG * 500) { wFill = 0; steadyG = NAN; return; }
  wWin[wPos] = plat.lastG; wPos = (wPos + 1) % W_N;
  if (wFill < W_N && ++wFill < W_N) return;
  float lo = wWin[0], hi = wWin[0], sum = 0;
  for (uint8_t i = 0; i < W_N; i++) { lo = min(lo, wWin[i]); hi = max(hi, wWin[i]); sum += wWin[i]; }
  float mean = sum / W_N;
  if (hi - lo < max(120.0f, mean * 0.06f) && (isnan(steadyG) || mean > steadyG)) steadyG = mean;
}

// Weight in grams: at once if it is already steady. expectG = last saved weight (0 = none): if the cat reads much
// lighter it is probably not all on the platform yet, so give it until WEIGH_MS.
bool weighStable = false;
float weighCat(float expectG) {
  uint32_t t0 = millis();
  while (millis() - t0 < WEIGH_MS) {
    trackPlat();
    if (!isnan(steadyG) && steadyG > expectG * 0.75) break;
    pollCommands();
    uiTick();
  }
  weighStable = !isnan(steadyG);
  return weighStable ? steadyG : plat.live();
}

// ------------------------------------------------------------------ auger
void stepperRun(long steps, bool forward) {
  digitalWrite(PIN_EN, LOW);
  digitalWrite(PIN_DIR, forward ^ AUGER_INVERT ? HIGH : LOW);
  delayMicroseconds(10);
  unsigned us = 2000;                                     // simple linear ramp from 2 ms to STEP_US
  for (long i = 0; i < steps; i++) {
    digitalWrite(PIN_STEP, HIGH); delayMicroseconds(4);
    digitalWrite(PIN_STEP, LOW);
    delayMicroseconds(us);
    if (us > STEP_US) us -= 4;
  }
}
void stepperOff() { digitalWrite(PIN_EN, HIGH); }

// Turn the auger in half turns until the bowl has `grams` more food. Returns grams added; sets result.
const char *dispenseResult = "ok";
bool dispenseTurned = false;                               // the auger did turn
float dispense(float grams) {
  dispenseTurned = false;
  float start = bowl.grams(4), lastG = start;
  if (isnan(start)) { dispenseResult = "bowl_scale_error"; return 0; }
  float target = start + grams;
  uint8_t noGain = 0, jams = 0;
  dispenseResult = "ok";
  uiProg = 0; uiDraw();
  for (uint8_t chunk = 0; ; chunk++) {
    if (chunk >= MAX_CHUNKS) { dispenseResult = "timeout"; break; }
    stepperRun(STEPS_PER_REV / 2, true); dispenseTurned = true;
    delay(350);                                            // let the kibble settle
    float now = bowl.grams(4);
    if (isnan(now)) { dispenseResult = "bowl_scale_error"; break; }
    if (now >= target - BOWL_TOL_G) break;
    if (now - lastG < 0.8) noGain++; else noGain = 0;
    if (noGain >= NO_GAIN_CHUNKS) {                        // jam or empty: back off a quarter turn, retry
      stepperRun(STEPS_PER_REV / 4, false);
      noGain = 0;
      if (++jams >= MAX_JAMS) { dispenseResult = "no_food_or_jam"; break; }
    }
    lastG = now;
    uiProg = (now - start) / grams; uiTick();
    pollCommands();
  }
  stepperOff();
  uiProg = -1;
  float added = bowl.grams(8) - start;
  return added > 0 ? added : 0;
}

// ------------------------------------------------------------------ state machine
enum State { IDLE, WAIT_TAG, EATING } state = IDLE;
uint32_t wakeMs = 0;                      // when the ToF saw the cat
uint32_t stateMs = 0, awayMs = 0, lastStatusMs = 0, lastZeroMs = 0;
int curCat = -1;
char curTag[15] = "";
float bowlAfter = NAN, dispensedG = 0;

void setState(uint8_t s) { state = (State)s; stateMs = millis(); }   // uint8_t: the IDE's auto-prototypes can't see State

void sendStatus() {
  ev(F("status"));
  kv(F("state"), state == IDLE ? "idle" : state == WAIT_TAG ? "wait_tag" : "eating");
  kn(F("dist_mm"), distMm, 0);
  kn(F("plat_g"), plat.live(), 0);
  float bg = bowl.live();
  if (!isnan(bg)) lastBowlG = bg;
  kn(F("bowl_g"), bg, 1);
  kn(F("day"), today(), 0); kv(F("clock"), dayBase < 0 ? "no" : "yes");
  kv(F("tof"), haveTof ? "ok" : "missing");
  kv(F("oled"), haveOled ? "ok" : "missing");
  kv(F("nfc"), haveNfc ? "ok" : "missing");
  out(F("}")); endl();
  if (state == IDLE) idleScreen(false);
}

// Sleeping cat with today's total; the bottom line swaps between the bowl and the web page's address.
// force = switch to it; else refresh only.
char netText[22] = "";
bool idleSwap = false;
void idleScreen(bool force) {
  if (!force && uiMood != M_SLEEP) return;
  float fed = 0;
  for (uint8_t i = 0; i < MAX_CATS; i++) fed += store.cats[i].fedToday10 / 10.0;
  char l2[22], l3[24], a[8], b[8];
  dtostrf(fed, 1, 0, a); dtostrf(max(0.0f, lastBowlG), 1, 0, b);
  snprintf(l2, sizeof l2, "Fed %s g", a);
  idleSwap = !idleSwap;
  if (idleSwap && netText[0]) snprintf(l3, sizeof l3, "%s", netText);
  else snprintf(l3, sizeof l3, "Bowl: %s g", b);
  screen(M_SLEEP, "Ready", l2, l3);
}

void sendCats() {
  ev(F("cats")); kn(F("day"), today(), 0); kv(F("clock"), dayBase < 0 ? "no" : "yes"); out(F(",\"cats\":["));
  bool first = true;
  for (uint8_t i = 0; i < MAX_CATS; i++) {
    Cat &c = store.cats[i];
    if (!c.tag[0]) continue;
    if (!first) out(F(","));
    first = false;
    out(F("{\"tag\":\"")); out(c.tag); out(F("\""));
    kv(F("name"), c.name);
    kn(F("kg"), c.lastKg10 / 10.0, 1);
    kn(F("over_kg"), c.overKg10 / 10.0, 1);
    kv(F("overweight"), overweight(c) ? "yes" : "no");
    kn(F("daily_g"), dailyFor(c), 1);
    kn(F("meals"), c.mealsToday, 0);
    kn(F("fed_g"), c.fedToday10 / 10.0, 1);
    out(F("}"));
  }
  out(F("]}")); endl();
}

void reply(bool ok, const char *msg) {
  ev(F("reply")); kv(F("ok"), ok ? "yes" : "no"); kv(F("msg"), msg); out(F("}")); endl();
}

// A tag was touched: weigh the cat, save the weight, then serve a third of its daily food if a meal is due.
// i = -1 for a tag that isn't saved yet: it is added once there is a real weight. False = not weighed, try again.
bool serveCat(int i, const char *tag) {
  rollDay();
  bool isNew = i < 0;
  screen(M_LOOK, isNew ? "Hello!" : store.cats[i].name, "Weighing...", "Stand still, please");
  uint32_t tagMs = millis();
  float kg = weighCat(isNew ? 0 : store.cats[i].lastKg10 * 100.0) / 1000.0;
  ev(F("timing")); kn(F("tag_ms"), tagMs - wakeMs, 0); kn(F("weigh_ms"), millis() - tagMs, 0);
  kv(F("steady"), weighStable ? "yes" : "no"); out(F("}")); endl();
  bool inRange = !isnan(kg) && kg >= CAT_MIN_KG && kg <= CAT_MAX_KG;
  if (isNew) {
    const char *why = NULL;
    if (!inRange || !weighStable) why = "not_weighed";
    else for (uint8_t k = 0; k < MAX_CATS; k++) if (!store.cats[k].tag[0]) { i = k; break; }
    if (!why && i < 0) why = "memory_full";
    if (why) {
      screen(M_HUH, "Who?", "New friend!", i < 0 && inRange && weighStable ? "Memory is full" : "Step on the scale");
      ev(F("unknown_tag")); kv(F("tag"), tag); kv(F("why"), why); out(F("}")); endl();
      return false;
    }
    Cat &n = store.cats[i];
    memset(&n, 0, sizeof(Cat)); runs[i] = CatRun{0, false};
    strncpy(n.tag, tag, 14);
    snprintf(n.name, sizeof n.name, "Cat_%s", tag + strlen(tag) - 4);   // rename it on the web page
    n.overKg10 = OVER_KG10;
  }
  curCat = i;
  Cat &c = store.cats[i];
  CatRun &r = runs[i];
  // a moving cat gives a poor number: then keep the last good weight if there is one
  bool weighed = inRange && (weighStable || !c.lastKg10);
  if (weighed) { c.lastKg10 = (uint16_t)(kg * 10 + 0.5); saveStore(); }
  else kg = c.lastKg10 / 10.0;
  if (isNew) { ev(F("new_cat")); kv(F("tag"), c.tag); kv(F("name"), c.name); kn(F("cat_kg"), kg, 2); out(F("}")); endl(); }
  sendCats();                                             // the web page shows the weight straight away

  uint8_t due = MEALS;                                    // meals released so far today
  int h = hourNow();
  if (h >= 0) { due = 0; for (uint8_t k = 0; k < MEALS; k++) if (h >= MEAL_HOUR[k]) due++; }
  float daily = dailyFor(c), fed = c.fedToday10 / 10.0;
  // what is left of today's food, shared over the meals that are left: corrects a serving that ran over
  float portion = c.mealsToday < MEALS ? min((daily - fed) / (MEALS - c.mealsToday), PORTION_MAX_G) : 0;
  const char *why = NULL;
  if (!c.lastKg10) why = "not_weighed";
  else if (c.mealsToday >= MEALS || portion < 2) why = "daily_limit";
  else if (c.mealsToday >= due || (r.everFed && millis() - r.lastFeedMs < (h < 0 ? NOCLOCK_GAP_MS : MEAL_GAP_MS))) why = "too_soon";

  char l2[22], l3[24];
  dtostrf(kg, 3, 1, l2); strcat(l2, weighed ? " kg" : " kg (last)");
  if (why) {
    if (!strcmp(why, "too_soon") && h >= 0 && c.mealsToday >= due) snprintf(l3, sizeof l3, "Next meal at %d:00", MEAL_HOUR[due]);
    else snprintf(l3, sizeof l3, "%s", why[0] == 't' ? "Not yet, come back!" : why[0] == 'n' ? "Step on the scale" : "All done for today");
    screen(M_SAD, c.name, l2, l3);
    ev(F("skip")); kv(F("tag"), c.tag); kv(F("name"), c.name); kn(F("cat_kg"), kg, 2);
    kv(F("weighed"), weighed ? "yes" : "no"); kv(F("why"), why);
    kn(F("fed_today_g"), fed, 0); out(F("}")); endl();
    dispensedG = 0; bowlAfter = bowl.grams(8);
    return true;
  }
  char pg[8]; dtostrf(portion, 2, 0, pg);
  snprintf(l2, sizeof l2, "Serving %s g", pg);
  screen(M_EAT, c.name, l2);
  dispensedG = dispense(portion);
  // an empty food box or a jam that gave nothing is not a meal: the cat can try again
  if (dispensedG >= 1 || (dispenseTurned && strcmp(dispenseResult, "no_food_or_jam"))) {
    r.lastFeedMs = millis(); r.everFed = true;
    c.mealsToday++; c.fedToday10 += (uint16_t)(dispensedG * 10 + 0.5);
    if (dayBase < 0) fedNoClock = true;
    saveStore();
  }
  bowlAfter = bowl.grams(8);
  dtostrf(dispensedG, 2, 0, pg);
  bool okFed = !strcmp(dispenseResult, "ok");
  snprintf(l2, sizeof l2, "%s g served", pg);
  screen(okFed ? M_LOVE : M_SAD, c.name, l2, okFed ? "Bon appetit!" : "Check the food box!");
  ev(F("fed")); kv(F("tag"), c.tag); kv(F("name"), c.name); kn(F("cat_kg"), kg, 2);
  kv(F("weighed"), weighed ? "yes" : "no"); kn(F("target_g"), portion, 1); kn(F("served_g"), dispensedG, 1);
  kv(F("result"), dispenseResult); kn(F("meal"), c.mealsToday, 0);
  kn(F("fed_today_g"), c.fedToday10 / 10.0, 0); out(F("}")); endl();
  sendCats();
  return true;
}

void endSession() {
  if (curCat >= 0 && !isnan(bowlAfter)) {
    float now = bowl.grams(8);
    float eaten = isnan(now) ? NAN : max(0.0f, bowlAfter - now);
    ev(F("ate")); kv(F("tag"), store.cats[curCat].tag); kv(F("name"), store.cats[curCat].name);
    kn(F("eaten_g"), eaten, 1); kn(F("served_g"), dispensedG, 1); out(F("}")); endl();
  }
  curCat = -1; curTag[0] = 0; bowlAfter = NAN;
  idleScreen(true);
  setState(IDLE);
}

// ------------------------------------------------------------------ commands
char cmdBuf[96]; uint8_t cmdLen = 0;
char usbBuf[96]; uint8_t usbLen = 0;

void handleCommand(char *line) {
  char *cmd = strtok(line, " ");
  if (!cmd) return;
  for (char *p = cmd; *p; p++) *p = toupper(*p);
  char *a1 = strtok(NULL, " "), *a2 = strtok(NULL, " "), *a3 = strtok(NULL, " ");
  if (!strcmp(cmd, "PING")) { ev(F("pong")); out(F("}")); endl(); }
  else if (!strcmp(cmd, "STATUS")) sendStatus();
  else if (!strcmp(cmd, "CATS")) sendCats();
  else if (!strcmp(cmd, "DAY") && a1 && a2) {
    bool first = dayBase < 0;
    dayBase = atol(a1); secBase = strtoul(a2, NULL, 10); clockSetMs = millis(); rollDay();
    if (first) reply(true, "clock set");
  }
  else if (!strcmp(cmd, "NET")) { strncpy(netText, a1 ? a1 : "", sizeof netText - 1); }
  else if (!strcmp(cmd, "FEED") && a1) {
    if (state != IDLE) { reply(false, "busy"); return; }
    float g = constrain(atof(a1), 1, PORTION_MAX_G);
    screen(M_EAT, "Snack!", "Serving...");
    float got = dispense(g);
    ev(F("manual_feed")); kn(F("target_g"), g, 1); kn(F("served_g"), got, 1); kv(F("result"), dispenseResult);
    out(F("}")); endl();
    idleScreen(true);
  }
  else if (!strcmp(cmd, "TARE") && a1) {
    bool bowlSide = toupper(a1[0]) == 'B';
    bool ok = bowlSide ? bowl.tare() : plat.tare();
    if (ok) saveStore();
    reply(ok, bowlSide ? "bowl tared" : "platform tared");
  }
  else if (!strcmp(cmd, "CAL") && a1 && a2) {         // put a known weight on, then CAL BOWL 200
    bool bowlSide = toupper(a1[0]) == 'B';
    Hx711 &h = bowlSide ? bowl : plat;
    float known = atof(a2);
    long r = h.readAvg(20);
    if (r == LONG_MIN || known <= 0 || r == h.offset) { reply(false, "calibration failed"); return; }
    h.scale = (r - h.offset) / known;
    saveStore();
    reply(true, bowlSide ? "bowl calibrated" : "platform calibrated");
  }
  else if (!strcmp(cmd, "SETCAT") && a1 && a2 && a3) {
    size_t tl = strlen(a1);
    bool hex = true;
    for (char *p = a1; *p; p++) { *p = toupper(*p); if (!isxdigit(*p)) hex = false; }
    if (!hex || (tl != 8 && tl != 14)) { reply(false, "tag must be 8 or 14 hex chars"); return; }
    int i = findCat(a1);
    if (i < 0) for (uint8_t k = 0; k < MAX_CATS; k++) if (!store.cats[k].tag[0]) { i = k; break; }
    if (i < 0) { reply(false, "no free slot (8 cats max)"); return; }
    Cat &c = store.cats[i];
    bool isNew = strcmp(c.tag, a1) != 0;
    strncpy(c.tag, a1, 14); c.tag[14] = 0;
    strncpy(c.name, a2, 12); c.name[12] = 0;
    for (char *p = c.name; *p; p++) if (!isalnum(*p) && *p != '-') *p = '_';   // keeps the JSON valid
    c.overKg10 = constrain(atoi(a3), 20, 120);
    if (isNew) { c.lastKg10 = 0; c.mealsToday = 0; c.fedToday10 = 0; runs[i] = CatRun{0, false}; }
    saveStore();
    reply(true, "cat saved");
    sendCats();
  }
  else if (!strcmp(cmd, "DELCAT") && a1) {
    for (char *p = a1; *p; p++) *p = toupper(*p);
    int i = findCat(a1);
    if (i < 0) { reply(false, "no such tag"); return; }
    if (i == curCat) { reply(false, "busy: this cat is at the feeder"); return; }
    memset(&store.cats[i], 0, sizeof(Cat)); runs[i] = CatRun{0, false};
    saveStore();
    reply(true, "cat deleted");
    sendCats();
  }
  else reply(false, "unknown command");
}

void pollLine(Stream &s, char *buf, uint8_t &len) {
  while (s.available()) {
    char c = s.read();
    if (c == '\r') continue;
    if (c == '\n') { buf[len] = 0; if (len) handleCommand(buf); len = 0; continue; }
    if (len < 95) buf[len++] = c;
  }
}
void pollCommands() { pollLine(ESP, cmdBuf, cmdLen); pollLine(Serial, usbBuf, usbLen); }

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  ESP.begin(115200);
  pinMode(PIN_STEP, OUTPUT); pinMode(PIN_DIR, OUTPUT); pinMode(PIN_EN, OUTPUT);
  stepperOff();
  pinMode(PIN_TOF_XSHUT, OUTPUT); digitalWrite(PIN_TOF_XSHUT, HIGH);
  delay(20);
  plat.begin(); bowl.begin();
  loadStore();
  Wire.begin();
  haveOled = oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  Wire.setClock(400000);                         // faster I2C so the face animates smoothly
  screen(M_HAPPY, "MeowTech", "Waking up...", "Smart Cat Feeder");
  tof.setTimeout(100);
  haveTof = tof.init();
  if (haveTof) tof.startContinuous();      // back to back, no pause in between
  nfc.begin();                                   // opens Serial2 at 115200 and wakes the PN532
  NFC_SER.setTimeout(30);                        // a "no tag" answer is shorter than the library reads
  haveNfc = nfc.getFirmwareVersion() != 0;
  if (haveNfc) nfc.setPassiveActivationRetries(0xFF);   // keep searching until there is a tag
  bool nfcGain = haveNfc && nfcSetGain();
  // tare both scales at power-on: keep the platform and the bowl empty while it starts
  bowl.tare();                                   // fresh zero each boot; the calibration scale comes from EEPROM
  if (plat.tare()) {
    // something heavy on it already (a cat, after a power blink)? then use the last good zero instead
    float extra = (plat.offset - store.platOffset) / plat.scale;
    if (store.platOffset && extra > 500 && extra < CAT_MAX_KG * 1000) plat.offset = store.platOffset;
    else saveStore();
  }
  rollDay();
  endl();                                        // ends a line that a restart cut short
  ev(F("boot")); kv(F("tof"), haveTof ? "ok" : "missing"); kv(F("oled"), haveOled ? "ok" : "missing");
  kv(F("nfc"), haveNfc ? "ok" : "missing"); kv(F("nfc_gain"), nfcGain ? "set" : "default");
  out(F("}")); endl();
  delay(800);
  idleScreen(true);
  setState(IDLE);
}

void loop() {
  pollCommands();
  rollDay();
  distMm = readDist();
  trackPlat(); bowl.poll();
  uint32_t now = millis();

  switch (state) {
    case IDLE: {
      if (distMm < WAKE_MM) {
        nfcSearching = false; wakeMs = now;
        screen(M_LOOK, "Hello!", "Who's there?", "Show me your tag");
        setState(WAIT_TAG);
        break;
      }
      // auto-zero the platform every 10 min while nobody is near and it reads close to zero
      if (now - lastZeroMs > 600000UL) {
        lastZeroMs = now;
        float g = plat.grams(8);
        if (!isnan(g) && fabs(g) < 150) plat.tare();
      }
      break;
    }
    case WAIT_TAG: {
      char tag[15];
      if (readTag(tag)) {
        strcpy(curTag, tag);
        if (serveCat(findCat(tag), curTag)) { setState(EATING); awayMs = 0; }
        else {                             // new tag but no cat on the platform: keep listening
          uint32_t t0 = millis();
          while (millis() - t0 < 600) { trackPlat(); pollCommands(); uiTick(); }
          screen(M_LOOK, "Hello!", "Hop on the", "platform + touch tag");
          setState(WAIT_TAG);
        }
      } else if (now - stateMs > TAG_WAIT_MS) {
        if (distMm > LEAVE_MM) { idleScreen(true); setState(IDLE); }
        else stateMs = now - TAG_WAIT_MS / 2;   // still there, no tag: keep listening a bit longer
      }
      break;
    }
    case EATING: {
      if (distMm > LEAVE_MM) {
        if (!awayMs) awayMs = now;
        if (now - awayMs > LEFT_CONFIRM_MS) endSession();
      } else awayMs = 0;
      break;
    }
  }

  uiTick();
  if (now - lastStatusMs > (state == IDLE ? 5000UL : 2000UL)) { lastStatusMs = now; sendStatus(); }
}
