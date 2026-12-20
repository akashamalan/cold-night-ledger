# Cold Night Ledger · Winter Hacks 2026

## One winter decision

A family is about to heat a bedroom on a cold night. What can they do safely? Cold Night Ledger puts a short Hindi warning next to the local forecast. Someone investigating a past incident can follow the same district back to its original news reports.

The starter dataset contains 17 reviewed records from 15 districts across eight states and union territories. Those reports describe 43 deaths and 16 people hospitalised. They give a minimum within a small sample. None cites a postmortem confirming carbon monoxide. The interface shows whether the attribution came from an official or doctor, or from the article alone. Coverage differs across winters.

## How it works

The dashboard uses plain JavaScript and Leaflet. Python reads English RSS headlines and proposes fields. A reviewer opens the article and checks the facts before publishing. A manual form covers missed reports. Tomorrow's forecast minimum in Indian time stands in for the coming night's low. A missing or misdated value is unavailable. The cutoffs trigger general reminders and cannot estimate who will be harmed.

AWS SAM packages four Lambda functions. The template connects API Gateway, DynamoDB, EventBridge, SNS and Polly. The demo runs on one computer, without an AWS account. SAM CLI validates the template and builds the functions. `run_aws.py` reads that built template, creates its table in DynamoDB Local and sends each web request to the function the template names. Emails are printed in the terminal, and Hindi speech comes from an installed voice or a bundled recording. Cloud deployment, email delivery and Polly playback remain unverified.

## What fought back

- The starter had five extractor tests. The later review and forecast code described in the plan was missing. We added the handlers and tests around the existing records.
- The first collector queued buying guides and safety tips. Requiring both an appliance and incident wording narrowed the results. The revised local run read 13 headlines and queued two for human review. These figures describe a single run.
- A map provider returned tiles with an API-key message despite a successful HTTP response. A browser check exposed that. The map now uses NASA GIBS relief and borders, which need no key.
- Windows held SQLite files open during test cleanup. Closing connections after each request fixed the failures.
- This machine had no Hindi browser voice. A labelled Piper recording now works offline.

## Evidence and next steps

On 19 December the local app retrieved 15 district lows from Open-Meteo. The tests include simulated AWS integrations. No accuracy or behaviour-change claim is supported. Before wider use, a native speaker should review the transcript and audio, and local reviewers should check district coverage and the reminder settings.

The project uses the supplied co-ledger starter. OpenAI Codex assisted with implementation and testing. Claude Code assisted with the interface redesign. See README for data, audio and software credits.
