/*
  Smart Cat Feeder - ESP32 DevKit V1 (SLAVE)
  ==========================================
  WiFi side of the feeder. The Arduino Mega does all the feeding; this board:
    - shows a web page (http://catfeeder.local or the IP on the feeder's screen): live status, each cat's weight
      and food, the daily log, the event log, manual feed, tare / calibrate, and the cat list
    - saves the food given per cat per day in flash (LittleFS, /daily.csv), so it survives a power cut
    - keeps the last 60 events (fed, ate, skip, unknown tag ...) with the time they happened
    - sends the Mega the local day number from NTP, so "fed today" resets at midnight
    - only uses your WiFi (secrets.h): it has no network of its own and keeps trying until it is connected

  Board: "ESP32 Dev Module" (esp32 core 3.x). No extra libraries.
  Setup: copy secrets.example.h to secrets.h and fill it in.
  Link: Serial2, RX2 = GPIO16 (from Mega TX1 18 through the PCB divider: 2.2k in series, 2 x 2.2k to GND = 3.3 V), TX2 = GPIO17 (to Mega RX1 19), 115200.
*/
#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <time.h>
#include <LittleFS.h>
#include <vector>
#include "secrets.h"

const int PIN_MEGA_RX = 16, PIN_MEGA_TX = 17, PIN_LED = 2;
struct DayRow { long day; String tag, name; float kg, given, eaten; int meals; float seenG; int seenMeals; };
HardwareSerial &MEGA = Serial2;
WebServer server(80);

String lastStatus = "{}";
String lastCats = "{\"t\":\"cats\",\"cats\":[]}";
String lastUnknownTag = "";
const int LOG_N = 60;
String logLines[LOG_N];
int logHead = 0, logCount = 0;
bool wifiUp = false;
uint32_t lastDaySentMs = 0, lastPollMs = 0, lastWifiTryMs = 0;

// ------------------------------------------------------------------ helpers
long daysFromCivil(int y, unsigned m, unsigned d) {       // Howard Hinnant's algorithm
  y -= m <= 2;
  const long era = (y >= 0 ? y : y - 399) / 400;
  const unsigned yoe = (unsigned)(y - era * 400);
  const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097L + (long)doe - 719468L;
}

String nowText() {
  struct tm t;
  if (!getLocalTime(&t, 0)) return String("t+") + String(millis() / 1000) + "s";
  char b[24];
  strftime(b, sizeof b, "%Y-%m-%d %H:%M:%S", &t);
  return String(b);
}

void sendDay() {
  struct tm t;
  if (!getLocalTime(&t, 0)) return;
  long day = daysFromCivil(t.tm_year + 1900, t.tm_mon + 1, t.tm_mday);
  long sec = t.tm_hour * 3600L + t.tm_min * 60L + t.tm_sec;
  MEGA.printf("DAY %ld %ld\n", day, sec);
  lastDaySentMs = millis();
}

void sendNet() {                         // the address, for the feeder's own screen
  MEGA.printf("NET %s\n", wifiUp ? WiFi.localIP().toString().c_str() : "No_WiFi");
}

void addLog(const String &line) {
  String rec = "{\"time\":\"" + nowText() + "\",\"ev\":" + line + "}";
  logLines[logHead] = rec;
  logHead = (logHead + 1) % LOG_N;
  if (logCount < LOG_N) logCount++;
}

// ------------------------------------------------------------------ daily log (kept in flash)
// One row per cat per day. The Mega reports each cat's total for today; `seen*` is its last report, so the row stays
// right even if a message is lost or the Mega's own total starts again from zero.
std::vector<DayRow> days;
const size_t MAX_ROWS = 800;             // about a year for two cats; the oldest row goes first
bool fsOk = false;

String jget(const String &j, const char *key) {           // value of "key" in one flat JSON object
  String k = String("\"") + key + "\":";
  int a = j.indexOf(k);
  if (a < 0) return "";
  a += k.length();
  if (j[a] == '"') { int b = j.indexOf('"', a + 1); return b < 0 ? String("") : j.substring(a + 1, b); }
  int b = a;
  while (b < (int)j.length() && j[b] != ',' && j[b] != '}') b++;
  return j.substring(a, b);
}

String dayText(long day) {
  time_t t = (time_t)day * 86400;
  struct tm m; gmtime_r(&t, &m);
  char b[12]; strftime(b, sizeof b, "%Y-%m-%d", &m);
  return String(b);
}

void saveDays() {                        // write a new file, then swap it in: a power cut can't spoil the old one
  if (!fsOk) return;
  File f = LittleFS.open("/daily.new", "w");
  if (!f) return;
  bool ok = true;
  for (auto &d : days)
    if (!f.printf("%ld,%s,%s,%.1f,%.1f,%.1f,%d,%.1f,%d\n", d.day, d.tag.c_str(), d.name.c_str(), d.kg, d.given, d.eaten,
                  d.meals, d.seenG, d.seenMeals)) ok = false;
  f.close();
  if (ok) LittleFS.rename("/daily.new", "/daily.csv");
}

void loadDays() {
  fsOk = LittleFS.begin(true);
  if (!fsOk) { Serial.println("flash storage failed: the daily log won't be kept"); return; }
  File f = LittleFS.open("/daily.csv", "r");
  if (!f) return;
  while (f.available()) {
    String l = f.readStringUntil('\n');
    String p[9]; int n = 0, a = 0;
    while (n < 9) { int b = l.indexOf(',', a); p[n++] = b < 0 ? l.substring(a) : l.substring(a, b); if (b < 0) break; a = b + 1; }
    if (n < 9) continue;
    days.push_back({p[0].toInt(), p[1], p[2], p[3].toFloat(), p[4].toFloat(), p[5].toFloat(), (int)p[6].toInt(), p[7].toFloat(), (int)p[8].toInt()});
  }
}

DayRow &dayRow(long day, const String &tag, const String &name) {
  for (int i = (int)days.size() - 1; i >= 0; i--) if (days[i].day == day && days[i].tag == tag) return days[i];
  if (days.size() >= MAX_ROWS) days.erase(days.begin());
  days.push_back({day, tag, name, 0, 0, 0, 0, 0, 0});
  return days.back();
}

long localDay() {                        // today's day number, or -1 without a clock
  struct tm t;
  if (!getLocalTime(&t, 0)) return -1;
  return daysFromCivil(t.tm_year + 1900, t.tm_mon + 1, t.tm_mday);
}

void logCats(const String &line) {       // {"t":"cats","day":..,"clock":"yes","cats":[{..},{..}]}
  if (jget(line, "clock") != "yes") return;
  long day = jget(line, "day").toInt();
  bool changed = false;
  int a = line.indexOf("{\"tag\"");
  while (a >= 0) {
    int b = line.indexOf('}', a);
    if (b < 0) break;
    String c = line.substring(a, b + 1);
    String tag = jget(c, "tag"), name = jget(c, "name");
    float g = jget(c, "fed_g").toFloat(), kg = jget(c, "kg").toFloat();
    int m = jget(c, "meals").toInt();
    bool have = false;
    for (auto &d : days) if (d.day == day && d.tag == tag) have = true;
    if (have || m > 0 || g > 0) {        // the row starts with the first meal of the day
      DayRow &d = dayRow(day, tag, name);
      if (fabsf(g - d.seenG) > 0.05 || m != d.seenMeals) {
        d.given += g >= d.seenG ? g - d.seenG : g;
        d.meals += m >= d.seenMeals ? m - d.seenMeals : m;
        d.seenG = g; d.seenMeals = m; changed = true;
      }
      if (d.name != name || fabsf(d.kg - kg) > 0.05) { d.name = name; d.kg = kg; changed = true; }
    }
    a = line.indexOf("{\"tag\"", b);
  }
  if (changed) saveDays();
}

void logEvent(const String &line, const String &type) {
  long day = localDay();
  if (day < 0) return;
  if (type == "ate") {
    float e = jget(line, "eaten_g").toFloat();
    if (e < 0.5) return;
    dayRow(day, jget(line, "tag"), jget(line, "name")).eaten += e;
  } else {                               // manual_feed: not for one cat, so it has its own row
    float g = jget(line, "served_g").toFloat();
    if (g < 0.5) return;
    DayRow &d = dayRow(day, "-", "Feed_now_button");
    d.given += g; d.meals++;
  }
  saveDays();
}

// one JSON object per line from the Mega
String megaBuf;
void pollMega() {
  while (MEGA.available()) {
    char c = MEGA.read();
    if (c == '\r') continue;
    if (c != '\n') { if (megaBuf.length() < 2500) megaBuf += c; continue; }
    String line = megaBuf; megaBuf = "";
    line.trim();
    if (!line.startsWith("{") || !line.endsWith("}")) continue;
    Serial.println(line);
    if (line.indexOf("\"t\":\"status\"") > 0) {
      lastStatus = line;
      if (jget(line, "clock") == "no") { sendDay(); sendNet(); }   // it restarted and we missed its boot message
      continue;
    }
    if (line.indexOf("\"t\":\"cats\"") > 0) { lastCats = line; logCats(line); continue; }
    if (line.indexOf("\"t\":\"unknown_tag\"") > 0) {
      int a = line.indexOf("\"tag\":\"");
      int b = a > 0 ? line.indexOf('"', a + 7) : -1;
      if (b > a && b - (a + 7) <= 14) lastUnknownTag = line.substring(a + 7, b);
    }
    String type = jget(line, "t");
    if (type == "boot") { sendDay(); sendNet(); MEGA.print("CATS\n"); }
    if (type == "ate" || type == "manual_feed") logEvent(line, type);
    addLog(line);
  }
}

bool authed() {
  if (strlen(WEB_PASS) == 0) return true;
  if (server.authenticate(WEB_USER, WEB_PASS)) return true;
  server.requestAuthentication();
  return false;
}

// ------------------------------------------------------------------ web page
const char PAGE[] PROGMEM = R"HTML(<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Cat Feeder</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#f4f1ec;color:#222}
header{background:#d9734a;color:#fff;padding:12px 16px;font-size:20px;font-weight:600}
main{max-width:860px;margin:auto;padding:12px}
section{background:#fff;border-radius:10px;padding:12px 14px;margin:10px 0;box-shadow:0 1px 3px #0002}
h2{font-size:16px;margin:0 0 8px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px}
.k{font-size:12px;color:#777}.v{font-size:20px;font-weight:600}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:5px;border-bottom:1px solid #eee;text-align:left}
input{padding:6px;width:90px}button{padding:6px 10px;margin:2px;border:0;border-radius:6px;background:#4a6fa5;color:#fff;cursor:pointer}
button.d{background:#b04a3a}#log{max-height:320px;overflow:auto;font-size:13px}
.note{font-size:12px;color:#777}
</style></head><body><header>Smart Cat Feeder</header><main>
<section><h2>Now</h2><div class="grid" id="st"></div></section>
<section><h2>Actions</h2>
Feed <input id="fg" type="number" value="10" min="1" max="40"> g <button onclick="cmd('FEED '+v('fg'))">Feed now</button><br>
<button onclick="cmd('TARE BOWL')">Tare bowl (empty)</button>
<button onclick="cmd('TARE PLAT')">Tare platform (empty)</button><br>
Calibrate: put a known weight on, then
<select id="cs"><option>BOWL</option><option>PLAT</option></select>
<input id="cw" type="number" value="200"> g <button onclick="cmd('CAL '+v('cs')+' '+v('cw'))">Calibrate</button>
</section>
<section><h2>Cats</h2><table id="cats"></table>
<p class="note">A new cat is added by itself: it stands on the platform and touches its tag. Press Edit to give it a name.
Food per day comes from its weight and is split into 3 meals, from 7:00, 13:00 and 19:00. A cat above its
overweight limit gets the average amount, 36 g a day. Amounts are guidelines only: check them with your vet.</p>
Tag <input id="ct" style="width:150px"> Name <input id="cn"> Overweight above <input id="co" type="number" step="0.1" min="2" max="12" value="6.0"> kg
<button onclick="saveCat()">Save cat</button></section>
<section><h2>Daily food log</h2><div style="max-height:360px;overflow:auto"><table id="dy"></table></div>
<p class="note">Saved by itself in the feeder's memory. <a href="/daily.csv">Download as a spreadsheet (CSV)</a></p></section>
<section><h2>Events</h2><div id="log"></div></section>
</main><script>
const v=id=>document.getElementById(id).value.trim();
async function cmd(c){await fetch('/api/cmd',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:'c='+encodeURIComponent(c)});setTimeout(load,800);}
function saveCat(){if(!v('ct')||!v('cn')){alert('Fill in the tag and the name');return;}
 cmd(['SETCAT',v('ct'),v('cn').replace(/\s+/g,'_'),Math.round(parseFloat(v('co'))*10)||60].join(' '));}
function btn(td,t,f,c){const b=document.createElement('button');b.textContent=t;b.className=c||'';b.onclick=f;td.appendChild(b);}
function cell(tr,t){const td=document.createElement('td');td.textContent=t;tr.appendChild(td);return td;}
async function load(){
 const s=await (await fetch('/api/status')).json();
 const st=document.getElementById('st');st.innerHTML='';
 const m=s.mega||{};
 [['State',m.state],['Distance',m.dist_mm+' mm'],['Platform',m.plat_g+' g'],['Bowl',m.bowl_g+' g'],
  ['ToF / OLED / NFC',(m.tof||'?')+' / '+(m.oled||'?')+' / '+(m.nfc||'?')],['WiFi',s.wifi],['Time',s.time]].forEach(([k,x])=>{
  const d=document.createElement('div');d.innerHTML='<div class="k"></div><div class="v"></div>';
  d.children[0].textContent=k;d.children[1].textContent=x===undefined?'-':x;st.appendChild(d);});
 if(s.unknown_tag&&!v('ct'))document.getElementById('ct').value=s.unknown_tag;
 const c=await (await fetch('/api/cats')).json();const t=document.getElementById('cats');t.innerHTML='';
 const h=t.insertRow();['Name','Weight','Food per day','Per meal','Meals today','Given today','Tag',''].forEach(x=>cell(h,x));
 (c.cats||[]).forEach(k=>{const r=t.insertRow();[k.name,k.kg?k.kg+' kg'+(k.overweight==='yes'?' (overweight)':''):'not weighed',
  k.daily_g+' g',(k.daily_g/3).toFixed(1)+' g',k.meals+' of 3',k.fed_g+' g',k.tag].forEach(x=>cell(r,x));const td=cell(r,'');
  btn(td,'Edit',()=>{const s=(i,x)=>document.getElementById(i).value=x;s('ct',k.tag);s('cn',k.name);s('co',k.over_kg);document.getElementById('cn').focus();});
  btn(td,'Delete',()=>{if(confirm('Delete '+k.name+'?'))cmd('DELCAT '+k.tag)},'d');});
 const dd=await (await fetch('/api/daily')).json();const y=document.getElementById('dy');y.innerHTML='';
 const yh=y.insertRow();['Date','Cat','Weight','Meals','Food given','Eaten'].forEach(x=>cell(yh,x));
 if(!dd.length)cell(y.insertRow(),'No meals yet');
 dd.forEach(d=>{const r=y.insertRow();[d.date,d.name.replace(/_/g,' '),d.kg?d.kg+' kg':'-',d.meals,d.given+' g',d.kg?d.eaten+' g':'-'].forEach(x=>cell(r,x));});
 const l=await (await fetch('/api/log')).json();const lg=document.getElementById('log');lg.innerHTML='';
 l.reverse().forEach(e=>{const d=document.createElement('div');const ev=e.ev||{};let txt=e.time+'  '+ev.t;
  if(ev.name)txt+='  '+ev.name;if(ev.served_g!==undefined)txt+='  served '+ev.served_g+' g';
  if(ev.eaten_g!==undefined)txt+='  ate '+ev.eaten_g+' g';if(ev.cat_kg!==undefined)txt+='  cat '+ev.cat_kg+' kg';
  if(ev.result&&ev.result!=='ok')txt+='  ('+ev.result+')';if(ev.why)txt+='  ('+ev.why+')';
  if(ev.t==='unknown_tag')txt+='  '+ev.tag;if(ev.msg)txt+='  '+ev.msg;d.textContent=txt;lg.appendChild(d);});
}
load();setInterval(load,3000);
</script></body></html>)HTML";

void handleRoot() { if (!authed()) return; server.send_P(200, "text/html", PAGE); }

void handleStatus() {
  if (!authed()) return;
  String wifi = WiFi.isConnected() ? WiFi.SSID() + " " + WiFi.localIP().toString() + " (" + WiFi.RSSI() + " dBm)" : String("down");
  String j = "{\"mega\":" + lastStatus + ",\"wifi\":\"" + wifi + "\",\"time\":\"" + nowText() +
             "\",\"unknown_tag\":\"" + lastUnknownTag + "\"}";
  server.send(200, "application/json", j);
}

void handleCats() {
  if (!authed()) return;
  server.send(200, "application/json", lastCats);
}

void handleLog() {
  if (!authed()) return;
  String j = "[";
  for (int i = 0; i < logCount; i++) {
    int k = (logHead - logCount + i + LOG_N) % LOG_N;
    if (i) j += ",";
    j += logLines[k];
  }
  j += "]";
  server.send(200, "application/json", j);
}

String num(float v) { return String(v, 1); }

void handleDaily() {                     // newest first
  if (!authed()) return;
  String j = "[";
  int n = 0;
  for (int i = (int)days.size() - 1; i >= 0 && n < 120; i--, n++) {
    DayRow &d = days[i];
    if (n) j += ",";
    j += "{\"date\":\"" + dayText(d.day) + "\",\"name\":\"" + d.name + "\",\"kg\":" + num(d.kg) + ",\"meals\":" + d.meals +
         ",\"given\":" + num(d.given) + ",\"eaten\":" + num(d.eaten) + "}";
  }
  server.send(200, "application/json", j + "]");
}

void handleDailyCsv() {
  if (!authed()) return;
  String c = "Date,Cat,Tag,Weight kg,Meals,Food given g,Eaten g\n";
  for (auto &d : days)
    c += dayText(d.day) + "," + d.name + "," + d.tag + "," + num(d.kg) + "," + d.meals + "," + num(d.given) + "," + num(d.eaten) + "\n";
  server.sendHeader("Content-Disposition", "attachment; filename=cat_feeder_daily.csv");
  server.send(200, "text/csv", c);
}

// Only these commands are passed to the Mega; anything else is refused.
bool allowed(const String &c) {
  static const char *ok[] = {"PING", "STATUS", "CATS", "FEED ", "TARE ", "CAL ", "SETCAT ", "DELCAT "};
  for (const char *p : ok) if (c.startsWith(p) || c == String(p)) return true;
  return false;
}

void handleCmd() {
  if (!authed()) return;
  String c = server.arg("c");
  c.trim();
  for (size_t i = 0; i < c.length(); i++) if (c[i] < 32 || c[i] > 126) { server.send(400, "text/plain", "bad characters"); return; }
  if (c.length() == 0 || c.length() > 90 || !allowed(c)) { server.send(400, "text/plain", "command not allowed"); return; }
  MEGA.print(c); MEGA.print('\n');
  addLog("{\"t\":\"web_cmd\",\"msg\":\"" + c + "\"}");
  server.send(200, "text/plain", "sent");
}

// ------------------------------------------------------------------ setup / loop
void startWifi() {
  WiFi.softAPdisconnect(true);           // never a network of its own
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("catfeeder");
  WiFi.setAutoReconnect(true);
  WiFi.setSleep(false);                  // the page answers faster
  configTzTime(TZ_INFO, "pool.ntp.org", "time.nist.gov");
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  lastWifiTryMs = millis();
}

void checkWifi() {
  uint32_t now = millis();
  bool up = WiFi.isConnected();
  if (up != wifiUp) {
    wifiUp = up;
    if (up) {
      Serial.printf("WiFi OK (%s): http://%s  (or http://catfeeder.local)\n", WIFI_SSID, WiFi.localIP().toString().c_str());
      MDNS.end();
      if (MDNS.begin("catfeeder")) MDNS.addService("http", "tcp", 80);
    } else Serial.println("WiFi lost, trying again");
    lastWifiTryMs = now;
    sendNet();
  }
  if (!up && now - lastWifiTryMs > 20000) {
    lastWifiTryMs = now;
    Serial.printf("Still looking for %s\n", WIFI_SSID);
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASS);
  }
  digitalWrite(PIN_LED, up ? HIGH : (now / 500) % 2);
}

void setup() {
  Serial.begin(115200);
  MEGA.setRxBufferSize(4096);            // the Mega may talk while a page is being sent
  MEGA.begin(115200, SERIAL_8N1, PIN_MEGA_RX, PIN_MEGA_TX);
  pinMode(PIN_LED, OUTPUT);
  loadDays();
  startWifi();
  server.on("/", handleRoot);
  server.on("/api/status", handleStatus);
  server.on("/api/cats", handleCats);
  server.on("/api/log", handleLog);
  server.on("/api/daily", handleDaily);
  server.on("/daily.csv", handleDailyCsv);
  server.on("/api/cmd", HTTP_POST, handleCmd);
  server.begin();
  MEGA.print("CATS\nSTATUS\n");
}

void loop() {
  checkWifi();
  server.handleClient();
  pollMega();
  uint32_t now = millis();
  if (now - lastDaySentMs > 600000UL || (lastDaySentMs == 0 && now - lastPollMs > 1000)) sendDay();
  if (now - lastPollMs > 30000UL) { lastPollMs = now; MEGA.print("CATS\n"); sendNet(); }
}
