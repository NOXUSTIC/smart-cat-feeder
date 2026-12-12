// Copy this file to secrets.h (same folder) and fill it in. secrets.h is git-ignored.
#pragma once

#define WIFI_SSID     "your-wifi-name"
#define WIFI_PASS     "your-wifi-password"

// Web page login (user "admin"). Leave WEB_PASS empty ("") for no login - not recommended.
#define WEB_USER      "admin"
#define WEB_PASS      "change-me"

// If your WiFi can't be reached, the ESP32 starts its own network "CatFeeder" with this password (8+ chars).
#define AP_PASS       "catfeeder"

// Your time zone (POSIX TZ string), used for "fed today" totals that reset at local midnight.
//   UTC: "UTC0"   Bangladesh: "<+06>-6"   India: "IST-5:30"   UK: "GMT0BST,M3.5.0/1,M10.5.0"
//   US Eastern: "EST5EDT,M3.2.0,M11.1.0"
#define TZ_INFO       "UTC0"
