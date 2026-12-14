# SchoolHeat — ESP32 local logging and phone push setup

## Install SchoolHeat and use it offline

SchoolHeat is a Progressive Web App (PWA). Publish it on an HTTPS host such as
GitHub Pages, open it online once on each device, then use the browser's
**Install app** or **Add to Home Screen** option. The app shell is cached for
offline startup. Readings and settings are saved in that browser's local
storage, so each device has its own local copy; offline changes do not
automatically sync between devices.

## SchoolHeat interface

The interface uses the SchoolHeat campus palette: warm chalk neutrals, deep
canopy green, and restrained sun and terracotta accents. It has a collapsible
desktop navigation rail and a mobile navigation drawer. The theme can be
changed in Settings. Adaptive campus accents and the unified accent mode apply
to the default SchoolHeat palette. Users can choose one of the SchoolHeat,
Canopy, Lagoon, Solar, Twilight, Sunset, Coral, Mint, Ocean, Violet, Monochrome, or Warm-field palettes, pick from 24 one-tap color swatches, or open the
optional full-spectrum color picker. The selected color subtly tints backgrounds
and surfaces; text, borders, and accents are adjusted for contrast in both themes.
Custom choices also offer Balanced, Warm, and Cool harmony modes that generate
a coordinated accent pair rather than replacing the full app with one flat color.
Reset to SchoolHeat restores the default visual system. Heat-risk colors remain
fixed so their meanings do not change. None of these options changes
measurements, heat-index categories, or forecasts. The About tab explains
SchoolHeat's purpose, workflow, the DepEd 4H heat-index bands, data limits, and
heat-safety guardrails. It also links to the Sensor Monitor, Campus Map, and
Hotlines. This visual update does not change heat-index calculations, stored
readings, sensor communication, or forecast evaluation. See
`manual/APP_OPERATION_MANUAL-en.md` for a step-by-step end-user guide to the
app screens and daily workflows. Tagalog, Bisaya, and Waray copies are in the
same folder, and the app's Settings/About pages open a reader tab for the copy
matching the selected language, with a download button inside. The reader also
follows the app's current light/dark theme and accent colors.
Reading freshness describes the age of saved data; it is not proof that a
sensor is currently connected. Each navigation item now opens one distinct
page: device sync is part of Sensor Monitor, analytics stays with Reading
History, and alert controls are grouped under Settings. The alert activity
list shows recorded risk readings, not notification-delivery receipts.

The Language setting offers English, Tagalog, Bisaya (Cebuano), and Waray. It
translates the navigation, common Monitor, History, Map, and Hotlines labels,
selected safety guidance, and the About page. Sensor/location names and some
detailed technical messages remain in English. Settings also includes a Text
size slider and exact number field for any value from 50% to 250%. The choice is
saved in that browser and is also passed to the manual reader so the guide uses
the same text size.

The Monitor includes a Sensor Trust summary of saved ESP32 records, reported
device health, and observed logging gaps. It does not claim that a device is
currently connected or calibrated, and it does not calculate an accuracy
percentage. The About page's Ask SchoolHeat assistant answers a fixed set of
questions locally from saved non-demo records and documented app behavior. It
does not send questions or readings to an AI service.

History displays up to 50 readings per page. Search and status filters cover
all saved readings. Use the trash button beside a History entry to delete that
reading from this browser. Deleting a local reading immediately updates the app's
local 30-minute forecast; it does not change the separately published CSV dataset.

History has one file action. **Choose data file** imports a CSV or XLSX into this
browser's `sh_readings`, converts the valid imported rows to the six-column
forecast CSV, and sends that CSV to the forecast upload Worker in the same step.
The Worker validates the readings, replaces `data/schoolheat_readings.csv`, and
the commit triggers exactly one Python forecast job. After the upload, the app
checks the published forecast automatically and updates the dashboard as soon as
the new `forecast.json` appears, so no manual refresh is needed. No sign-in,
access code, or rate-limit prompt is shown. This means anyone who opens the app
can replace the published forecast; the simplification was requested explicitly.
The GitHub token stays in the Worker secret and is never in the static app. Demo
readings are never uploaded.

Forecasts in the app are 30-minute estimates computed locally from eligible,
non-demo readings saved in this browser. The app validates up to 30 non-overlapping,
time-ordered holdouts and does not select a best model until at least 10 are
available. It compares Random Forest, XGBoost, and LightGBM. The paper's
primary selection criterion was pooled RMSE, and the browser panel uses holdout
RMSE for the same purpose.

The comparison panel reports MAE, RMSE, MAPE, R², and how often an actual
Hinga-or-Hinto heat index (33°C or higher) is predicted below that threshold.
MAPE omits holdouts with an actual value of zero, for which percentage error is
undefined. The comparison also shows the time span of its holdout readings, and
the forecast panel records when its prediction was generated. The forecast is
not a measured value or an official safety decision, and sensor calibration is
not verified by the forecast.

The source data is `data/schoolheat_readings.csv`, a six-column CSV with
`date`, `timestamp`, `device_id`, `temperature_c`, `relative_humidity_pct`, and
`heat_index_c`. `data/schoolheat_forecast_source.json` supplies the human-readable
series label and note; it does not add readings or map pins. The job uses the
metadata's device ID by default, then the first sorted device ID; set the
`FORECAST_DEVICE_ID` repository variable to override it. The label is not mapped
to a campus map pin because no verified device-to-pin mapping was supplied.

To regenerate locally, install `requirements-forecast.txt` and run
`python scripts/generate_forecast.py`. The GitHub Actions workflow
`.github/workflows/generate-forecast.yml` runs daily, can be started manually,
and also runs when `data/schoolheat_readings.csv` changes on `main`. It writes
`forecast.json`; it does not send SMS, change firmware, or publish the upload
Worker on its own beyond the workflow's own repository commit. This published
dataset is separate from the app's local 30-minute forecast.

The upload Worker lives in `forecast-upload-worker/`. Deploy it to Cloudflare
Workers with `GITHUB_TOKEN` configured as a Worker secret. The GitHub token needs
contents write access to this repository; the forecast job starts from the
workflow's push trigger. Until that secret is configured, the upload card will
report that upload is not configured.

App-generated demo readings are excluded from both the app's local forecast
training and validation and the separately published CSV dataset. The published
dataset is generated from the last uploaded source CSV, not directly from
ordinary browser readings, so deleting a local reading does not retroactively
change it.

The dashboard uses the DepEd 4H labels: Hayo (<27°C), Hinay (27–32°C), Hinga
(33–41°C), and Hinto (42°C or higher). The 29 existing campus sites remain
mapped; Einstein, Newton, and Locke classrooms are additional Monitor location
choices and are not shown as map pins because verified coordinates were not
provided.

The dashboard marks the latest saved reading **RECENT** for up to 15 minutes,
then **STALE**; it also flags missing or invalid timestamps. Freshness is based
on the reading timestamp, not a sensor connection, and a recent label does not
confirm sensor calibration. The response guide provides general prompts for
each 4H level; follow school policy and local advisories.

The campus view uses one flat map: the school-provided Mahaplag National High
School campus image with 29 heat pins, zoom controls, and status tooltips.
The pin positions follow the building numbers marked by the user on a copy of
that same image; they are not measured coordinates. The dashboard campus card
is only a preview of this same flat map and opens it. There is no second map,
pointer tilt, or 3D-style effect. A verified 3D campus model, approved student
comfort-feedback collection, and PDF reporting are not included; no geometry
or feedback data is invented to simulate those features.

The dashboard links to the interactive map, forecast, history analytics, and
the local Ask SchoolHeat assistant. Its forecast preview and Forecast tab both
read the same local 30-minute forecast; they state how many eligible examples
were used and never present the prediction as a live sensor measurement. Device
health shows the last response and saved ESP32/DHT22 history; it does not claim
that a device is currently connected or calibrated.

The dashboard's mapped-pin coverage figure matches saved location names to the
29 marker positions in the campus map. Repeated map labels can share one saved
record. The figure can include demo, stale, and historical readings, so it is
not a live sensor-coverage measure. A lightweight original campus illustration
is used as a visual motif only; it is not a site map or a measurement of shade.

Offline mode does not provide internet services: Firebase sync and phone push
alerts need internet. For sensor readings, install the published GitHub Pages
app and open it online once so its shell is cached. Wi-Fi sync uses the
ESP32's configured `DEVICE_NAME` network, the local bridge
script, and **Auto-Read ESP32**.
Alternatively, **Sync via Bluetooth** connects from a Web Bluetooth-capable
desktop browser directly to the ESP32; it does not require joining the ESP32
Wi-Fi or running the bridge. Both methods import readings into that browser's
local history. Readings are not automatically shared between devices.
Set `DEVICE_NAME` to a different name (1–32 characters) before uploading to
each ESP32; that name is used for both Wi-Fi and Bluetooth. The app keeps each
board's readings separate by its chip ID.

## ESP32 + DHT22 local Wi-Fi logging

The ESP32 takes a sample as soon as it starts, even before a location or clock
has been set, then takes another sample every five minutes measured from
startup (for example, power-on at 8:01 means samples at about 8:01, 8:06, and
8:11). Syncing the clock does not reset this interval. Readings are kept in
onboard flash; a later sync assigns the selected location and reconstructs
timestamps for readings from the current powered session.
Auto-Read triggers an immediate sample when started, then imports new readings
over the ESP32's own Wi-Fi. This local setup does not require Firebase or
internet access for sensor readings. It does not send alerts to off-site
phones while the ESP32 is offline.

### Hardware and firmware

1. Connect the three-pin DHT22 module according to its printed labels:
   **VCC → ESP32 3V3**, **DATA → GPIO 4**, and **GND → GND**. Do not connect
   the sensor data pin to 5 V.
2. In `schoolheat-esp32.ino`, set `AP_PASSWORD` to a private Wi-Fi password of
   at least 8 characters. Do not commit the real password to GitHub. The bridge
   uses the password-protected ESP32 access point; no API token is needed.
3. In Arduino IDE, select an ESP32 WROOM development board and install
   **DHT sensor library** by Adafruit, **Adafruit Unified Sensor**, and
   **ArduinoJson**. Upload `schoolheat-esp32.ino` at 115200 baud. Open Serial
   Monitor at 115200 baud. The ESP32 prints the configured `DEVICE_NAME` for
   Wi-Fi and Bluetooth; its API is normally at `192.168.4.1`.
4. Keep the ESP32 powered from a separate USB power adapter when devices are
   disconnected. The DHT22 is sampled every five minutes. The 192 KiB flash
   log rotates out its oldest records when full so new readings continue to
   be saved.

If LittleFS cannot mount, the sketch formats its flash filesystem
automatically. Formatting erases any readings previously stored on the ESP32.
After uploading, check Serial Monitor at 115200 baud for
`LittleFS mounted successfully.` If the AP password is still a placeholder,
the ESP32 reports an error and does not start the access point.

If VS Code shows `file not found` underlines on the sketch's `#include` lines,
install or enable Microsoft's C/C++ extension and reopen the workspace. The
`.vscode/c_cpp_properties.json` file configures IntelliSense for the ESP32
Dev Module and Arduino packages installed on this laptop. These editor
underlines are separate from Arduino IDE compile errors; use **Verify** in
Arduino IDE to check whether the sketch itself compiles.

### Auto-Read through the laptop bridge

1. On the Windows laptop, while online, open the published app once to cache
   its files. Download or copy `start-local-bridge.ps1` to that laptop.
2. Power the assigned ESP32, connect the laptop to its
   configured `DEVICE_NAME` network using the private `AP_PASSWORD`, and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\start-local-bridge.ps1
   ```

   At the hidden prompt, enter the SMS provider credentials to enable SMS, or leave
   them blank if you only need sensor sync. Secrets stay outside saved browser code
   saved.
3. Keep the PowerShell window open. In the GitHub Pages app, go to **Monitor**,
   select the sensor location, and click **Auto-Read ESP32**. The first sync
   sets the ESP32 clock and location without triggering an extra sample.
   Auto-Read checks for saved readings every 20 seconds; the ESP32 samples
   every five minutes. If this browser's saved sync position is ahead of the
   device log, Auto-Read checks the available log again without deleting
   readings.
   The ESP32 must have the current sketch for paged history sync (10 readings
   per request). Keep the existing partition scheme and do not erase flash
   when uploading it.
4. The bridge runs only on localhost and only accepts this project's GitHub
   Pages origin. Each browser stores its own sync position and readings. The
   ESP32 keeps a rolling log and rotates out its oldest records when full.

### Sync via Bluetooth without the bridge

1. Upload the same updated firmware to each assigned ESP32. Each advertises
   using its configured **DEVICE_NAME** while continuing to sample every five minutes
   and save readings to its own flash.
2. Open the HTTPS GitHub Pages app in desktop Edge or Chrome. Go to **Monitor**,
   choose the sensor location, and click **Sync via Bluetooth**.
3. Select the matching **DEVICE_NAME** in the browser's Bluetooth
   prompt. Keep the
   laptop within Bluetooth range while the app imports readings. This sync
   only transfers saved data; it does not trigger a sample. You do not need to
   connect the laptop to the ESP32 Wi-Fi. The sync status reports whether the
   latest DHT22 read worked and whether its sample was saved.
4. The app saves imported readings in the current browser's local history and
   deduplicates them by ESP32 ID. The ESP32 continues logging when the laptop is
   off, provided the ESP32 stays powered; those readings are imported the next
   time Bluetooth sync completes.

   Bluetooth sync rescans the ESP32's stored log and deduplicates readings already
   in this browser, so records previously skipped before timestamp repair can be
   imported on a later sync.

Bluetooth sync requires Web Bluetooth support and a secure app context; use
the published HTTPS site for the supported workflow. Browser behavior for
opening `index.html` directly as a file can vary. Bluetooth access is granted
by the browser and is not protected by the Wi-Fi password; only use it in a
trusted environment. A device reboot without the app connected can leave
readings without reliable timestamps because this setup has no real-time
clock.

There is no RTC module in this setup. Keep the ESP32 powered while the laptop is
off. If the ESP32 itself loses power, it cannot take readings during that
outage; after it restarts, the laptop must reconnect to set its clock. Any
backlog from a reboot that was never time-synchronized is retained on the
ESP32 and is not imported with invented timestamps. Phone push and SMS need
internet and do not work while the laptop is off. SMS uses the hosted
Cloudflare Worker and the configured SMS provider; it does not use the local
ESP32 bridge or Firebase Functions.

The browser cannot directly fetch the ESP32's HTTP API from GitHub Pages HTTPS
in browsers that block mixed content. Use the local bridge for Wi-Fi sync or
Bluetooth sync to avoid that HTTP request. Keep the ESP32 API on its
password-protected access point; do not connect it to a public network.

SchoolHeat supports browser push and optional SMS text alerts for
Hinga/Hinto heat warnings. SMS is disabled by default. In **Settings**, enter
up to five Philippine mobile numbers and enable **SMS Alerts**.
Numbers are saved in that browser's local settings and sent through the
Cloudflare Worker only when an SMS alert is requested; only enter numbers
with their owners' consent. The in-app high-heat banner and notifications are
limited to new, valid, non-demo readings recorded within the 15-minute
freshness window. Repeated readings at the same risk level do not resend an
alert. Old, demo, and incomplete readings remain visible in history but are not
treated as active heat warnings. A recent saved reading still does not prove
that a sensor is currently connected. The Worker verifies Firebase
Anonymous Auth and App Check tokens, keeps the SMS provider API key in
Cloudflare secrets, and allows one SMS request every five minutes per account,
including test messages. The Worker uses **Semaphore** when `SEMAPHORE_API_KEY`
is set, then **IPROG SMS** when `IPROG_API_TOKEN` is set, then **PhilSMS** when
`PHILSMS_API_TOKEN` is set, then **ExSender** when `EXSENDER_API_KEY` is set,
and falls back to **SMS.to** when only `SMSTO_API_KEY` is set. SMS API PH is no
longer used. Semaphore supports Globe, Smart, Sun, and DITO, and its first
Sender Name is free once the account has a paid top-up; the dashboard blocks
the Sender Name form on a zero-credit account. Its approval form may also reject
accounts or sender names that look like one-off school tests, so submit the real
SchoolHeat alert use case. The default sender name is `SchoolHeat` and can be
overridden with the optional `SEMAPHORE_SENDERNAME` Worker value. IPROG
SMS is the paid fallback: it gives 5 free credits after student verification,
and reaching Smart/TNT requires an approved custom sender name. Store its token
as the `IPROG_API_TOKEN` Worker secret. PhilSMS is configured as a backup only:
the free Standard plan in the new dashboard has **0 SMS units**, a top-up is
required, and Sender ID registration requires business documents and does not
accept academic projects. Verify Globe, Smart/TNT, and DITO support and sender
approval before relying on delivery. No local bridge is needed for SMS (the
bridge remains optional for ESP32 Wi-Fi sync).

The **Hotlines** tab provides a one-tap link to the Philippine emergency
hotline (911), basic heat-distress guidance, and a local contact list. Add a
role and phone number there to save a contact in this browser's `localStorage`;
contacts can be edited or deleted, and **Call** opens the device dialer with a
`tel:` link. Local contacts are not verified, synced, hardcoded, or used for
SMS alerts. SchoolHeat is not an emergency dispatch or medical service; SMS
alerts do not contact emergency responders.

The app's cached offline shell does not make SMS available offline:
delivery needs internet. If internet is unavailable, up to 20 pending SMS are
saved in this browser and retried when the app is online again. The browser
must remain open for automatic retries. If the app is reopened with queued
alerts, SchoolHeat asks before retrying; choose **Cancel** to keep them queued
without sending during that session. In **Settings**, use **Retry Queued SMS**
to resume or **Cancel Queued SMS** to remove all pending SMS on this device
without clearing recipients or SMS settings. An SMS already being sent cannot
be cancelled. Queued phone numbers and message details remain in this
browser's local storage until sent; clearing the browser's site data deletes
them. The Worker caches completed requests by request ID to prevent replaying a
completed submission. Unclear provider responses are not retried automatically; check the active
provider's message logs before manually resending. Retryable rate-limit responses keep the
message queued and show the provider HTTP status and retry delay when available. For a
no-modem setup, keep the
laptop on its normal internet connection and sync readings over Bluetooth. If
using ESP32 Wi-Fi sync, the laptop needs a separate internet connection at the
same time (for example, wired Ethernet). The ESP32 access point itself does not
provide internet.

ExSender offers free trial credits and low per-message rates; SMS.to is a
pay-as-you-go fallback. Confirm the active provider's Philippines rate, trial
allowance, minimum top-up, and Sender ID requirements before adding funds.
Test SMS messages may use trial credits or account balance.

Push does not use SMS credits; receiving phones need Wi-Fi or mobile
data. Firebase Cloud Functions are used for phone push only. Deploying them
requires a Firebase billing-enabled (Blaze) project, and Google Cloud usage
may be billed. SMS needs Firebase Anonymous Auth and App Check, but does not
require enabling Blaze or deploying a Firebase Cloud Function. Cloudflare
Worker and Durable Object usage is subject to Cloudflare's plan and limits;
check current pricing and quotas.

## Requirements

- A public HTTPS hosting domain for SchoolHeat.
- A Semaphore account with an approved Sender Name and API key
  (`SEMAPHORE_API_KEY`), or an IPROG, ExSender, or SMS.to API key as a fallback.
  Configure an approved Sender ID if the active provider requires one.
- Confirm the active provider's trial eligibility, Philippines rates, and
  delivery to Globe, Smart/TNT, and DITO before relying on the service.
- For SMS: a Cloudflare account, Node.js/npm, a Firebase project configured in
  `cloud_config.js`, Firebase Anonymous Auth, and Firebase App Check.
- For phone push only: the Firebase CLI, an FCM Web Push certificate key, and
  a billing-enabled Firebase plan for deploying Cloud Functions.

## Configure and deploy

Firebase Anonymous Auth and App Check are used by both SMS and phone push.
The Firebase Cloud Functions steps below are only required for phone push;
SMS uses the hosted Cloudflare Worker and does not require Firebase Functions
or Firebase Blaze billing.

1. In Firebase Console, enable **Authentication → Sign-in method → Anonymous**.
2. In **App Check**, register the web app with reCAPTCHA Enterprise and add the
   HTTPS hosting domain. Put the public site key in `appCheckSiteKey` in
   `cloud_config.js`.
3. In **Project settings → Cloud Messaging → Web configuration**, generate or
   copy the Web Push certificate key pair. Put the public key in `vapidKey` in
   `cloud_config.js` if using phone push. Do not put a private key in the web
   app.
4. For phone push only, check Firebase pricing and enable billing if you
   accept the possible charges. From the project root, run:

   ```powershell
   firebase login
   firebase use schoolheat-final
   npm --prefix functions install
   ```

5. Deploy only the push functions if using phone push:

   ```powershell
   firebase deploy --only functions:registerPushDevice,functions:unregisterPushDevice,functions:sendHeatAlert
   ```

6. Deploy the SMS Worker. From the project root, run:

   ```powershell
   cd .\sms-worker
   npm install
   npm test
   npx wrangler login
   npm run deploy
   npx wrangler secret put SEMAPHORE_API_KEY
   # Optional: only if the approved sender name is not SchoolHeat.
   npx wrangler secret put SEMAPHORE_SENDERNAME
   # Fallbacks, only if needed:
   npx wrangler secret put IPROG_API_TOKEN
   npx wrangler secret put PHILSMS_API_TOKEN
   npx wrangler secret put EXSENDER_API_KEY
   npx wrangler secret put SMSTO_API_KEY
   ```

   Add the Semaphore key only after its sender name is approved; until then the
   IPROG fallback remains active. Enter provider API keys only at Wrangler's
   secret prompt. After deploy, copy the Worker URL printed by Wrangler into
   `smsWorkerUrl` in `cloud_config.js`, then publish the updated website. Do not
   put an API key or sender name in `cloud_config.js` or browser code. Check the
   active provider's pricing and Cloudflare's current limits and pricing for
   Workers and Durable Objects before deployment.

7. Deploy the web app to the configured HTTPS domain. In **Settings**, enter
   recipient numbers and enable **SMS Alerts**. Use **Send Test
   SMS** only when ready to spend credits. To use push, enable **Phone Push
   Alerts** on the laptop running SchoolHeat and on each receiving phone, allow
   browser notifications, and use **Send Test Phone Push**.

The device running SchoolHeat must be on to process new sensor readings and
send alerts. SMS needs internet and provider credits; up to 20 alerts are
queued in the browser while offline and retried after connectivity returns.
SMS is rate-limited to one request every five minutes per Firebase account.
Push recipients need internet to receive notifications, and phone push is limited
to one request every five minutes across the project. Push is sent to devices
that enabled SchoolHeat push; SMS is sent to the numbers entered in that
browser's Settings.
