# Winter Hacks handoff

## 1. Local milestone complete

Run `python run.py` at the project root. Open http://127.0.0.1:8765/ in Chrome. The bundled seed stays unchanged. The live forecast and RSS jobs run on startup. New entries need review. Local mode keeps messages on this computer.

On 19 December, local testing returned 17 reviewed entries and 15 valid lows for 20 December. The revised RSS run saw 13 headlines and queued 2. A second run can return different counts. No candidate was promoted into the real dataset. All 24 tests passed with mock dependencies installed. The interface was checked at 320, 390, 768, 980, 1280 and 1440 pixels. The build used SAM CLI 1.175.0 and Python 3.13.

## 2. Event requirements

[Winter Hacks](https://www.wemakedevs.org/aws/winter) accepts local work with AWS open-source tools including SAM CLI. Show the actual build in the video if the cloud stack is unavailable. Complete check-in and [student verification](https://bit.ly/abc-verify). The event says Sunday 20 December at midnight IST. Keep the earlier target of Saturday 19 December at 21:30 IST until the organisers clarify. Draft question for contact@wemakedevs.org or the official Discord follows.

> Does the Winter Hacks submission form close at 00:00 IST on 20 December, or at the end of 20 December? Can teams edit a submission before closing?

## 3. Optional cloud deployment, still unverified

The account owner performs these steps. AWS resources may incur charges. A budget sends notifications and cannot cap charges.

1. In AWS Billing and Cost Management → Budgets → Create budget, configure the planned USD 5 monthly alert with your email. Use a dedicated role or IAM Identity Center profile and a single region such as ap-south-1. Avoid root credentials.
2. Install AWS CLI, AWS SAM CLI and Python 3.13. Configure credentials locally using `aws configure sso` and the selected profile, or `aws configure`. Check the account and region locally.
3. From the project root in PowerShell, run the following. The default build needs a Python 3.13 executable in PATH. With Docker running, `sam build --use-container` is an alternative.

```powershell
aws sts get-caller-identity
aws configure get region
sam --version
Set-Location backend
sam validate --lint
sam build
sam deploy --guided
```

Use the stack name `cold-night-ledger`, confirm the intended region, allow creation of the Lambda roles and inspect the changes before confirming. Use a unique random AdminKey of at least 12 printable non-space ASCII characters, ideally 32. Keep it in a password manager. Do not save secrets to configuration files or share terminal output containing them. The read routes and subscription form are public. The review routes check the key in Lambda. Wait for CloudFormation completion. Copy ApiUrl and TableName from Outputs.

4. Seed once from the project root. Confirm the correct account and table before writing. The seed writes the original CL identifiers again if repeated.

```powershell
Set-Location ..
python -m pip install boto3
$table = Read-Host "CloudFormation TableName"
$api = (Read-Host "CloudFormation ApiUrl").TrimEnd("/")
python backend/seed.py $table
(Invoke-RestMethod "$api/ledger").Count
curl.exe -s -o NUL -w "%{http_code}" "$api/pending"
(Invoke-RestMethod -Method Post "$api/warn").voice
```

Expect the initial count 17, an unauthenticated 401 and a Polly voice if synthesis succeeds. Check Lambda logs on errors. Never paste secrets into chat.

5. Enter only the public ApiUrl into `site/config.js`. Run `python build_site.py` again. In Amplify Hosting, choose a manual deployment without Git and upload the rebuilt `amplify.zip`. The zip contains index.html at its root. The included pre-deploy zip has an empty API configuration.
6. In Lambda → Functions, find the stack's CollectFn and ForecastFn. Use Test with an empty JSON object for each. Check logs, then open `/tonight` on the API. Compare the date, fetch times, low temperatures and unavailable values with the dashboard. EventBridge runs the forecast at 10:30 UTC each day.
7. Use an email address you control. Get alerts → choose a state → request the email → confirm the SNS link. Verify the filter in SNS → Subscriptions. The demo uses one state per email. Check the Hindi button's actual voice label. Use the private review page to verify an article, correct the fields and publish only a genuine new supported report. Check the public page and inbox.
8. For a test in a private stack with only consenting test recipients, set ForecastFn → Configuration → Environment variables → TEST_THRESHOLD_C to a value **above** a valid forecast low. Run once. The comparison is less-than-or-equal, so lowering the threshold could prevent the test. Test messages are marked and use separate state/date keys. Remove the variable right away. Never run this on public subscribers.
9. Check the repository file list for credentials, local databases, logs and samconfig.toml before publishing from this project directory. Record a video under three minutes and submit the repository, writeup and video, plus a working hosted URL if deployed. Check each link signed out.
10. After judging, export any records you need first. From backend, use `sam delete --stack-name cold-night-ledger` to remove the stack and its table when ready. Delete the separate Amplify app in its console and check other retained resources and billing.

## Remaining limits

The application does not use Bedrock, a CO sensor, SMS or a risk score. Live email, AWS permissions and Polly are unverified. The RSS query can fail or return no suitable reports. Use the manual form with a genuine source. Obtain native Hindi review before wider use. Keep all demo claims tied to visible evidence.
