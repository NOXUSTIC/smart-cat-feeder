/*
  Smart Cat Feeder - Arduino Mega 2560 (MASTER)
  =============================================
  Runs the feeder on its own: wakes on the VL53L0X, reads the cat's NFC collar tag (PN532), weighs the
  cat (10 kg cell), works out the portion, turns the auger until the bowl scale (1 kg cell) shows that many
  grams, then measures how much the cat ate. Cat profiles and calibration live in EEPROM, so it works without
  the ESP32. The ESP32 (slave) adds WiFi: a web page, the event log and the clock.

  Pins: see docs/WIRING.md.  Board: "Arduino Mega or Mega 2560".
  Libraries: VL53L0X by Pololu, Adafruit PN532, Adafruit SSD1306 + Adafruit GFX (all in the Library Manager).

  Link to the ESP32: Serial1 (TX1 18 -> divider -> ESP32 GPIO16, RX1 19 <- ESP32 GPIO17), 115200 baud.
  Every message the Mega sends is one JSON object per line, e.g. {"t":"fed","tag":"04A1B2C3D4E580",...}.
  Commands are plain text lines, accepted from the ESP32 and from the USB serial monitor (115200):
    PING | STATUS | CATS | FEED <g> | TARE BOWL | TARE PLAT | CAL BOWL <g> | CAL PLAT <g>
    SETCAT <tag> <name> <g_per_kg_x10> <max_daily_g> <min_gap_min> | DELCAT <tag> | DAY <day> <sec_of_day>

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
const uint32_t LEFT_CONFIRM_MS = 8000;   // the cat must be away this long to end a session
const int STEPS_PER_REV = 200 * 8;       // NEMA 17 at 1/8 microstep (MS1 + MS2 HIGH)
const unsigned STEP_US = 600;            // cruise step period (about 62 rpm)
const bool AUGER_INVERT = false;         // flip if the auger turns the wrong way
const float BOWL_TOL_G = 1.5;            // stop when within this of the target
const uint8_t MAX_CHUNKS = 80;           // half turns per meal before giving up
const uint8_t NO_GAIN_CHUNKS = 4;        // half turns with no weight gain = jam or empty food box
const uint8_t MAX_JAMS = 3;
const float CAT_MIN_KG = 1.5, CAT_MAX_KG = 12.0;
const float PORTION_MAX_G = 40.0;        // hard cap per meal, whatever the profile says

// ------------------------------------------------------------------ HX711 (bit-banged, channel A, gain 128)
struct Hx711 {
  uint8_t dt, sck;
  long offset;
  float scale;                           // counts per gram
  void begin() { pinMode(sck, OUTPUT); digitalWrite(sck, LOW); pinMode(dt, INPUT); }
  long readRaw() {
    uint32_t t0 = millis();
    while (digitalRead(dt) == HIGH) { if (millis() - t0 > 200) return LONG_MIN; }
    long v = 0;
    noInterrupts();
    for (uint8_t i = 0; i < 24; i++) {
      digitalWrite(sck, HIGH); delayMicroseconds(1);
      v = (v << 1) | digitalRead(dt);
      digitalWrite(sck, LOW); delayMicroseconds(1);
    }
    digitalWrite(sck, HIGH); delayMicroseconds(1); digitalWrite(sck, LOW);   // 25th pulse: A, gain 128
    interrupts();
    if (v & 0x800000L) v |= 0xFF000000L;
    return v;
  }
  long readAvg(uint8_t n) {
    long s = 0; uint8_t k = 0;
    for (uint8_t i = 0; i < n; i++) { long r = readRaw(); if (r != LONG_MIN) { s += r; k++; } }
    return k ? s / k : LONG_MIN;
  }
  float grams(uint8_t n = 4) { long r = readAvg(n); return r == LONG_MIN ? NAN : (r - offset) / scale; }
  bool tare(uint8_t n = 16) { long r = readAvg(n); if (r == LONG_MIN) return false; offset = r; return true; }
};
Hx711 plat = {PIN_HX_PLAT_DT, PIN_HX_PLAT_SCK, 0, 21.0};    // default scales: CALIBRATE (CAL PLAT / CAL BOWL)
Hx711 bowl = {PIN_HX_BOWL_DT, PIN_HX_BOWL_SCK, 0, 420.0};

// ------------------------------------------------------------------ EEPROM: calibration + cat profiles
const uint16_t EE_MAGIC = 0xCAF9;     // changed with the NFC tag format: old EEPROM data is reset
const uint8_t MAX_CATS = 8;
struct Cat {
  char tag[15];          // NFC UID in hex: 8 chars (4-byte UID) or 14 (7-byte, NTAG), "" = empty slot
  char name[13];
  uint8_t gPerKg10;      // grams of food per kg of cat per meal, x10 (40 = 4.0 g/kg)
  uint16_t maxDailyG;    // daily cap
  uint16_t minGapMin;    // minimum minutes between meals
  uint16_t lastKg10;     // last good weight, kg x10 (used if the cat isn't fully on the platform)
};
struct Store {
  uint16_t magic;
  float platScale, bowlScale;
  long platOffset, bowlOffset;
  Cat cats[MAX_CATS];
} store;

struct CatRun { float fedTodayG; uint32_t lastFeedMs; bool everFed; };
CatRun runs[MAX_CATS];

void saveStore() {
  store.platScale = plat.scale; store.bowlScale = bowl.scale;
  store.platOffset = plat.offset; store.bowlOffset = bowl.offset;
  EEPROM.put(0, store);
}
void loadStore() {
  EEPROM.get(0, store);
  if (store.magic != EE_MAGIC) {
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
long today() {
  if (dayBase < 0) return (long)(millis() / 86400000UL);      // no clock yet: days since power-on
  return dayBase + (long)((secBase + (millis() - clockSetMs) / 1000UL) / 86400UL);
}
long lastDay = -1;
void rollDay() {
  long d = today();
  if (d != lastDay) { lastDay = d; for (uint8_t i = 0; i < MAX_CATS; i++) runs[i].fedTodayG = 0; }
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
  uint16_t d = tof.readRangeContinuousMillimeters();
  if (tof.timeoutOccurred() || d == 0) return 8190;
  return d;
}

// PN532 (HSU): ask for one ISO14443A tag (NTAG21x, MIFARE) at most every 150 ms. The reader answers
// "no tag" by itself after a few retries, so this blocks for a few tens of ms at most.
uint32_t lastNfcMs = 0;
bool readTag(char *tagOut) {
  if (!haveNfc || millis() - lastNfcMs < 150) return false;
  lastNfcMs = millis();
  while (NFC_SER.available()) NFC_SER.read();          // drop the tail of the last answer
  uint8_t uid[7], len = 0;
  if (!nfc.readPassiveTargetID(PN532_MIFARE_ISO14443A, uid, &len, 100) || len == 0 || len > 7) return false;
  static const char HX[] = "0123456789ABCDEF";
  for (uint8_t i = 0; i < len; i++) { tagOut[2 * i] = HX[uid[i] >> 4]; tagOut[2 * i + 1] = HX[uid[i] & 15]; }
  tagOut[2 * len] = 0;
  return true;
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

// Weigh the cat: wait for 10 readings in a row within +-60 g, up to 8 s.
float weighCat() {
  float win[10]; uint8_t n = 0; uint32_t t0 = millis(); float last = NAN;
  while (millis() - t0 < 8000) {
    float g = plat.grams(2);
    if (isnan(g)) continue;
    last = g;
    win[n % 10] = g; n++;
    if (n >= 10) {
      float lo = win[0], hi = win[0], s = 0;
      for (uint8_t i = 0; i < 10; i++) { lo = min(lo, win[i]); hi = max(hi, win[i]); s += win[i]; }
      if (hi - lo < 120) return s / 10.0;
    }
    pollCommands();
    uiTick();
  }
  return last;    // not stable: best effort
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
float dispense(float grams) {
  float start = bowl.grams(8), lastG = start;
  if (isnan(start)) { dispenseResult = "bowl_scale_error"; return 0; }
  float target = start + grams;
  uint8_t noGain = 0, jams = 0;
  dispenseResult = "ok";
  uiProg = 0; uiDraw();
  for (uint8_t chunk = 0; ; chunk++) {
    if (chunk >= MAX_CHUNKS) { dispenseResult = "timeout"; break; }
    stepperRun(STEPS_PER_REV / 2, true);
    delay(350);                                            // let the kibble settle
    float now = bowl.grams(8);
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
uint32_t stateMs = 0, awayMs = 0, lastStatusMs = 0, lastZeroMs = 0;
int curCat = -1;
char curTag[15] = "";
float bowlAfter = NAN, dispensedG = 0;

void setState(uint8_t s) { state = (State)s; stateMs = millis(); }   // uint8_t: the IDE's auto-prototypes can't see State

void sendStatus() {
  ev(F("status"));
  kv(F("state"), state == IDLE ? "idle" : state == WAIT_TAG ? "wait_tag" : "eating");
  kn(F("dist_mm"), distMm, 0);
  kn(F("plat_g"), plat.grams(2), 0);
  float bg = bowl.grams(2);
  if (!isnan(bg)) lastBowlG = bg;
  kn(F("bowl_g"), bg, 1);
  kn(F("day"), today(), 0);
  kv(F("tof"), haveTof ? "ok" : "missing");
  kv(F("oled"), haveOled ? "ok" : "missing");
  kv(F("nfc"), haveNfc ? "ok" : "missing");
  out(F("}")); endl();
  if (state == IDLE) idleScreen(false);
}

// Sleeping cat with today's total and what is left in the bowl. force = switch to it; else refresh only.

void idleScreen(bool force) {
  if (!force && uiMood != M_SLEEP) return;
  float fed = 0;
  for (uint8_t i = 0; i < MAX_CATS; i++) fed += runs[i].fedTodayG;
  char l2[22], l3[24], a[8], b[8];
  dtostrf(fed, 1, 0, a); dtostrf(max(0.0f, lastBowlG), 1, 0, b);
  snprintf(l2, sizeof l2, "Fed %s g", a);
  snprintf(l3, sizeof l3, "Bowl: %s g", b);
  screen(M_SLEEP, "Ready", l2, l3);
}

void sendCats() {
  ev(F("cats")); out(F(",\"cats\":["));
  bool first = true;
  for (uint8_t i = 0; i < MAX_CATS; i++) {
    Cat &c = store.cats[i];
    if (!c.tag[0]) continue;
    if (!first) out(F(","));
    first = false;
    out(F("{\"tag\":\"")); out(c.tag); out(F("\""));
    kv(F("name"), c.name);
    kn(F("g_per_kg"), c.gPerKg10 / 10.0, 1);
    kn(F("max_daily_g"), c.maxDailyG, 0);
    kn(F("min_gap_min"), c.minGapMin, 0);
    kn(F("last_kg"), c.lastKg10 / 10.0, 1);
    kn(F("fed_today_g"), runs[i].fedTodayG, 0);
    out(F("}"));
  }
  out(F("]}")); endl();
}

void reply(bool ok, const char *msg) {
  ev(F("reply")); kv(F("ok"), ok ? "yes" : "no"); kv(F("msg"), msg); out(F("}")); endl();
}

// Begin a session for a known cat: weigh, decide, dispense.
void serveCat(int i) {
  Cat &c = store.cats[i];
  CatRun &r = runs[i];
  rollDay();
  screen(M_LOOK, c.name, "Weighing...", "Step on the scale");
  float g = weighCat();
  float kg = g / 1000.0;
  bool weighed = !isnan(kg) && kg >= CAT_MIN_KG && kg <= CAT_MAX_KG;
  if (weighed) { c.lastKg10 = (uint16_t)(kg * 10 + 0.5); saveStore(); }
  else kg = c.lastKg10 / 10.0;

  float portion = kg * c.gPerKg10 / 10.0;
  float left = c.maxDailyG - r.fedTodayG;
  bool tooSoon = r.everFed && (millis() - r.lastFeedMs) < (uint32_t)c.minGapMin * 60000UL;
  portion = min(portion, min(left, PORTION_MAX_G));
  if (kg <= 0) portion = 0;

  char l2[22], l3[22];
  dtostrf(kg, 3, 1, l2); strcat(l2, weighed ? " kg" : " kg (last)");
  if (tooSoon || portion < 2) {
    snprintf(l3, sizeof l3, "%s", tooSoon ? "Not yet, come back!" : "All done for today");
    screen(M_SAD, c.name, l2, l3);
    ev(F("skip")); kv(F("tag"), c.tag); kv(F("name"), c.name); kn(F("cat_kg"), kg, 2);
    kv(F("weighed"), weighed ? "yes" : "no"); kv(F("why"), tooSoon ? "too_soon" : "daily_limit");
    kn(F("fed_today_g"), r.fedTodayG, 0); out(F("}")); endl();
    dispensedG = 0; bowlAfter = bowl.grams(8);
    return;
  }
  char pg[8]; dtostrf(portion, 2, 0, pg);
  snprintf(l2, sizeof l2, "Serving %s g", pg);
  screen(M_EAT, c.name, l2);
  dispensedG = dispense(portion);
  r.fedTodayG += dispensedG; r.lastFeedMs = millis(); r.everFed = true;
  bowlAfter = bowl.grams(8);
  dtostrf(dispensedG, 2, 0, pg);
  bool okFed = !strcmp(dispenseResult, "ok");
  snprintf(l2, sizeof l2, "%s g served", pg);
  screen(okFed ? M_LOVE : M_SAD, c.name, l2, okFed ? "Bon appetit!" : "Check the food box!");
  ev(F("fed")); kv(F("tag"), c.tag); kv(F("name"), c.name); kn(F("cat_kg"), kg, 2);
  kv(F("weighed"), weighed ? "yes" : "no"); kn(F("target_g"), portion, 1); kn(F("served_g"), dispensedG, 1);
  kv(F("result"), dispenseResult); kn(F("fed_today_g"), r.fedTodayG, 0); out(F("}")); endl();
}

void endSession() {
  if (curCat >= 0 && !isnan(bowlAfter)) {
    delay(1500);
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
  char *a1 = strtok(NULL, " "), *a2 = strtok(NULL, " "), *a3 = strtok(NULL, " "),
       *a4 = strtok(NULL, " "), *a5 = strtok(NULL, " ");
  if (!strcmp(cmd, "PING")) { ev(F("pong")); out(F("}")); endl(); }
  else if (!strcmp(cmd, "STATUS")) sendStatus();
  else if (!strcmp(cmd, "CATS")) sendCats();
  else if (!strcmp(cmd, "DAY") && a1 && a2) {
    dayBase = atol(a1); secBase = strtoul(a2, NULL, 10); clockSetMs = millis(); rollDay();
    reply(true, "clock set");
  }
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
  else if (!strcmp(cmd, "SETCAT") && a1 && a2 && a3 && a4 && a5) {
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
    c.gPerKg10 = constrain(atoi(a3), 5, 200);
    c.maxDailyG = constrain(atoi(a4), 5, 400);
    c.minGapMin = constrain(atoi(a5), 0, 1440);
    if (isNew) { c.lastKg10 = 0; runs[i] = CatRun{0, 0, false}; }
    saveStore();
    reply(true, "cat saved");
    sendCats();
  }
  else if (!strcmp(cmd, "DELCAT") && a1) {
    for (char *p = a1; *p; p++) *p = toupper(*p);
    int i = findCat(a1);
    if (i < 0) { reply(false, "no such tag"); return; }
    memset(&store.cats[i], 0, sizeof(Cat)); runs[i] = CatRun{0, 0, false};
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
  if (haveTof) tof.startContinuous(100);
  nfc.begin();                                   // opens Serial2 at 115200 and wakes the PN532
  NFC_SER.setTimeout(30);                        // a "no tag" answer is shorter than the library reads
  haveNfc = nfc.getFirmwareVersion() != 0;
  if (haveNfc) nfc.setPassiveActivationRetries(0x10);   // answer "no tag" quickly instead of waiting forever
  bool nfcGain = haveNfc && nfcSetGain();
  // tare both scales at power-on: keep the platform and the bowl empty while it starts
  plat.tare(); bowl.tare();                      // fresh zero each boot; the calibration scale comes from EEPROM
  rollDay();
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
  uint32_t now = millis();

  switch (state) {
    case IDLE: {
      if (distMm < WAKE_MM) {
        lastNfcMs = 0;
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
        int i = findCat(tag);
        if (i < 0) {
          screen(M_HUH, "Who?", "New friend!", tag);
          ev(F("unknown_tag")); kv(F("tag"), tag); out(F("}")); endl();
          delay(3000);
          setState(EATING);                // wait for it to leave before waking again
          awayMs = 0;
          break;
        }
        curCat = i;
        serveCat(i);
        setState(EATING);
        awayMs = 0;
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
  if (now - lastStatusMs > 5000) { lastStatusMs = now; sendStatus(); }
}
