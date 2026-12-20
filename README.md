# Cold Night Ledger

A family preparing to heat a room can check the forecast and play a Hindi safety message. A journalist can follow each reported incident back to its article and see who attributed the cause. Built for [Winter Hacks 2026](https://www.wemakedevs.org/aws/winter).

**Verified locally on 19 December 2026** — 17 original records, 43 reported deaths, 16 people reported hospitalised, 15 districts in 8 states and union territories. The local run retrieved all 15 forecast lows for 20 December from Open-Meteo. The queue contains unverified suggestions. AWS SAM validation and build passed. Cloud resources, SNS delivery, Amplify hosting and live Polly synthesis still need deployment and verification.

**Demo video** — https://youtu.be/n7r3q2U1P-8

**Live site** — https://akashamalan.github.io/cold-night-ledger/

The live site is the website only, hosted on GitHub Pages. It shows the saved reports and gets tonight’s forecast directly from Open-Meteo. The AWS backend is not behind it. Run that part on your own computer with the steps below.

## Try it locally

On Windows with Python installed, double-click **Start Cold Night Ledger.cmd**. It opens the dashboard in your browser and reuses the local server if it is already running.

From this directory with Python 3.11 or newer, run the following command.

```powershell
python run.py
```

Open [the dashboard](http://127.0.0.1:8765/) and [the review queue](http://127.0.0.1:8765/admin.html). Each start generates a new local admin key in `.local/admin-key.txt`. Use it only in the local form. Keep the terminal open. Ctrl+C stops the server.

- Startup loads the original records into SQLite once and refreshes weather and news in the background. It repeats them every three hours while it runs. The deployed version uses schedules.
- Select a forecast to locate its district. Select a ledger row to see the cause wording. A month chart shows reported deaths with every winter added together; select a month to filter. Two bar charts show deaths and hospitalisations by what was burning and by state; select a bar to filter. Filters update the map, totals, charts and ledger. Move the pointer over the map and scroll to zoom. The number on a pin is the reported deaths there, and nearby pins combine until you zoom in. The ice on the map shows where in India tonight’s forecast low is below about 10°C. It is drawn from 272 forecast points about 200 km apart, fetched once a day, and corrected near each listed district, so it is approximate. It changes by itself with each forecast and disappears when nowhere is that cold, as in summer or the monsoon. The language button also changes place names, map names and report details, using `site/hindi.js`. A newly approved report stays in its original wording until its Hindi is added there. Forecasts always cover the full district list.
- New manual records and RSS suggestions remain private until approved. Check the publisher, incident, counts, date, source link and possible duplicates before checking the box. Reject unrelated articles. Do not approve anything just for a demo.
- The local app prints message previews. Email signup appears only when the AWS deployment is connected. Until then, choosing a state shows tonight’s alert with buttons to send it on WhatsApp or by email. The email button opens Gmail on a computer and the mail app on a phone. Audio uses an installed Hindi voice or the bundled Piper recording. The AWS site tries Polly first.
- Opening `site/index.html` without the server gives the saved ledger, with the forecast fetched by the browser. Review and subscriptions need the API. Map tiles require internet access.

## Run the AWS version on this computer

This runs the functions that `sam build` produced, with [DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html) as the database. It needs no AWS account and no Docker. Install [SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), Python 3.13 and Java 17 or newer, then unpack DynamoDB Local into `.dynamodb-local` in your home folder.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
cd backend; sam build; cd ..
.\.venv\Scripts\python run_aws.py
```

`run_aws.py` reads the routes, handlers, settings, schedules and table from the built SAM template. Each Lambda function runs in its own process, and the terminal shows which one answered. It is a small stand-in for API Gateway and EventBridge, not an emulator of either. SNS and Polly exist only on AWS, so emails are printed and the bundled Hindi recording plays.

## How it works

```mermaid
flowchart LR
  Site[Browser or Amplify] --> API[API Gateway]
  API --> Ledger[LedgerFn]
  API --> Voice[WarnFn] --> Polly[Amazon Polly]
  Timer[EventBridge] --> News[CollectFn]
  Timer --> Forecast[ForecastFn]
  RSS[Google News RSS] --> News
  Weather[Open-Meteo] --> Forecast
  News --> DB[(DynamoDB)]
  Forecast --> DB
  Ledger <--> DB
  Ledger --> SNS[State-filtered SNS email]
  Forecast --> SNS
```

The HTML, CSS and browser JavaScript are in `site/`. Edit `index.template.html`, then run `python build_site.py` to refresh the public HTML, embedded records, safety text and Amplify zip. The Python handlers share `backend/src/storage.py`. `run.py` uses SQLite. `run_aws.py` and AWS use DynamoDB. Both store one item per record. This small prototype scans a paginated table. A larger service would need indexes and separate retention policies.

| Route | Role |
|---|---|
| GET /ledger | Public reviewed records only |
| GET /tonight | District forecasts, collection time and review counts |
| POST /warn | AWS Hindi MP3 from Polly, Kajal then Aditi |
| POST /subscribe | AWS email confirmation request for one state or UT |
| GET /pending | Admin queue |
| POST /manual | Admin candidate creation |
| POST /review | Admin approval or rejection of an existing candidate |

Local routes use the prefix `/api`. Admin routes require the `X-Admin-Key` header. The server checks a minimum length of 12 and compares the secret in constant time. The key is never included in the public build. The shared key is suitable for a small private review team. A public rollout needs named reviewer accounts and an audit trail.

## What the numbers mean

The supplied records are a documented minimum. Coverage varies by winter and cannot support a national estimate or trend. No supplied report cites postmortem confirmation of carbon monoxide. The ledger includes suspected suffocation and disputed appliances. One record relies on a headline and summary. The attribution describes the news source, not a medical diagnosis. Original incidents are in `data/ledger.json`. The app groups locality suffixes, including the two names for Tehri Garhwal, without changing those files. Manual records use the publication date marked with an asterisk. A plus after a total means some counts are unknown.

The collector checks English Google News RSS headlines every six hours. The keyword filter can miss incidents or match unrelated articles. Only the 15 districts in `gazetteer.py` can be approved. Add a verified district centre and rebuild the site before expanding coverage. Duplicate source URLs are blocked during intake. A reviewer still needs to spot multiple articles about one incident.

## Forecast method and safety

At 16:00 IST, and again without emails at 00:10, 06:10 and 12:10, ForecastFn asks for two daily minima in Asia/Kolkata. It accepts the second only when its date is tomorrow and its units are Celsius. This is a proxy for the overnight low at a district centre. Terrain and neighbourhoods vary. A timeout, missing value or date mismatch gives an unavailable reading and no alert for that district. The public API hides expired forecasts.

| Setting | Cold | Very cold |
|---|---|---|
| Plains | PLAIN_COLD_C ≤ 10°C | PLAIN_WAVE_C ≤ 4°C |
| Srinagar, Tehri Garhwal, Uttarkashi | HILL_COLD_C ≤ 5°C | HILL_WAVE_C ≤ 0°C |

These configurable reminders do not predict CO exposure. [IMD's criteria](https://mausam.imd.gov.in/pdfs/heatcolduser/faq.pdf) also consider observed temperatures, departures from normal, station coverage and duration. Neither tier declares an official cold wave. Check [IMD](https://mausam.imd.gov.in/) for official warnings. Hindi wording and pronunciation still need native-speaker review. See [CDC advice](https://www.cdc.gov/carbon-monoxide/about/index.html) and [India's emergency service](https://112.gov.in/).

A conditional write reserves one state and target date before publishing. A publish error releases the reservation. Delivery can still fail or repeat, for example if SNS accepts a message but the client times out. Approval emails are separate. Check logs for failures.

## Verification

```powershell
python -m unittest discover -s tests -v
```

24 tests run with the standard library. Install the optional mock dependencies in a virtual environment for all 27. No AWS account is needed for the mocks.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m unittest discover -s tests -v
```

See the [writeup](WRITEUP.md). Tests use fixtures and simulated failures. No extraction accuracy was measured.

## Team NEXIS 5.0

| Member | AWS part | Responsible for |
|---|---|---|
| Akash Amalan | AWS SAM | Team lead, setup and design |
| Rohithkumar K | AWS Lambda and API Gateway | Backend functions and web requests |
| Jarvis Steven | Amazon DynamoDB and EventBridge | Database, daily schedule and testing |
| Nevethaa R S | Amazon SNS and Polly | Email alerts, Hindi voice and documentation |

## How AI was used

Akash led the project and made the decisions. Two AI coding tools, OpenAI Codex and Claude Code, wrote most of the code.

| Part | What Akash did | What AI did |
|---|---|---|
| Design | Rejected the first designs, chose the painted-wall look and asked for changes screen by screen | Wrote the HTML and CSS, and drew the textures and the brazier |
| Map and charts | Asked for the ice layer, a clearer month chart and the yellow highlight | Wrote the map, ice layer and chart code |
| Hindi | Asked for the whole page to change language | Wrote the Hindi text. A native speaker has not reviewed it yet. |
| Backend and AWS | Chose to run the AWS version locally and set up the accounts | Wrote most of the Lambda functions, the SAM template and the local runner |
| Testing | Used the app and reported what was wrong or unclear | Wrote and ran the automated tests |
| Documents | Decided what to publish and how to present the team | Drafted the README, writeup and video script |

## Credits

- Weather data by [Open-Meteo.com](https://open-meteo.com/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The app selects tomorrow’s minimum and assigns its own categories.
- News reports linked in the ledger. Google News RSS supplies private review suggestions. Map relief and borders from [NASA EOSDIS GIBS](https://earthdata.nasa.gov/gibs), displayed with Leaflet. To use the OpenStreetMap base map instead, paste a free [CARTO basemaps key](https://carto.com/basemaps/apikey) into `MAP_KEY` in `site/config.js` and run `python build_site.py`. The app returns to the NASA map if the key is missing or rejected. DM Sans, Archivo and Leaflet licenses are in `site/vendor`.
- Hindi fallback MP3 synthesized locally with [Piper Priyamvada](https://huggingface.co/rhasspy/piper-voices/tree/main/hi/hi_IN/priyamvada/medium), trained by PravalX with AI4Bharat data. The recording is provided under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- Built from the supplied co-ledger starter. The painted-wall look follows hand-painted public notices on walls in India. Its textures were generated in code and its brazier is drawn as SVG.
