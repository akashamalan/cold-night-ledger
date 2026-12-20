# Cold Night Ledger · demo video, 2 minutes 40 seconds

Record the real app in a browser at full screen. Keep the admin key, email address, AWS account ID and private console tabs out of the recording. Sign in to the review page before you start. Keep the final video under three minutes.

| Time | Show | Say |
|---|---|---|
| 0:00–0:20 | The top of the page. Play the Hindi warning for a few seconds, then stop it. | “On cold nights in India, families bring a coal brazier, an angithi, into a closed room. The fumes can kill them in their sleep. This page starts with one warning, in Hindi, that anyone can play aloud.” |
| 0:20–0:40 | Scroll to tonight’s list. Select one district. | “This is tonight’s forecast low for 15 districts where such deaths were reported. Cold here is a reminder to heat safely. It does not measure carbon monoxide.” |
| 0:40–1:05 | The month chart. Select January, then select it again. Point at a bar so it turns yellow. | “We collected 17 news reports. They describe 43 deaths, and 28 of them were in January. 34 involved a coal fire or brazier. This is a minimum from a small sample, not a national count.” |
| 1:05–1:30 | The map. Scroll to zoom, select a pin, switch the ice off and on. | “Each number is the deaths reported in that place. The ice is tonight’s cold, drawn from the live forecast. It changes by itself every day, and disappears when nowhere is that cold.” |
| 1:30–1:45 | Select a table row and open its article. Then press the हिन्दी button. | “Every entry links to its article and says who suspected the cause. One button changes the whole page to Hindi, even the names on the map.” |
| 1:45–2:05 | The review page. Leave uncertain items pending. | “The app looks for new reports in the news, but headlines can be wrong. A person checks each one before it is published.” |
| 2:05–2:40 | A terminal. Show `sam build` finishing, then `run_aws.py` starting. Reload the page so new Lambda lines appear. End on the template or the README diagram. | “This is where AWS fits. AWS SAM builds four Lambda functions from one template. Here they run on my computer. This request goes to LedgerFn, which reads DynamoDB Local, Amazon’s own database. This one is ForecastFn, on its schedule. The same template deploys to AWS, where SNS sends the emails and Polly speaks the Hindi.” |

The rules say the video must show AWS being used, so do not cut the last part. Say that the app runs on your computer and is not deployed. Only claim a service works if it is seen working in the video.

## Before you record

```powershell
cd backend; sam build; cd ..
.\.venv\Scripts\python run_aws.py
```

Open http://127.0.0.1:8765 and wait until tonight’s temperatures appear. Do not show `.local/admin-key.txt`.
