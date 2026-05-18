# Feedback Processing System - Google Cloud Homework

A system that receives feedback via HTTP, analyzes sentiment, and sends alerts to Slack.

## Architecture

```
HTTP POST (Feedback)
  ↓
Publisher Function
  ↓
Pub/Sub Topic
  ├─ Positive Processor → Sentiment > 0.25 → Slack #followup
  └─ Negative Processor → Sentiment < -0.25 → Slack #support
```

## GCP Services Used

- Cloud Pub/Sub: Message routing
- Cloud Functions Gen2: Serverless processing
- Natural Language API: Sentiment analysis
- Secret Manager: Slack token storage

## Project Structure

```
├── publisher/               # HTTP endpoint
│   ├── main.py
│   └── requirements.txt
├── positive_processor/      # Positive sentiment handler
│   ├── main.py
│   └── requirements.txt
├── negative_processor/      # Negative sentiment handler
│   ├── main.py
│   └── requirements.txt
├── README.md (this file)
├── deploy_commands.md
└── Postman_Collection.json
```

## Setup

### 1. Enable APIs

```bash
export PROJECT_ID="your-project-id"
export REGION="us-central1"

gcloud services enable pubsub.googleapis.com cloudfunctions.googleapis.com \
  cloudbuild.googleapis.com logging.googleapis.com language.googleapis.com \
  secretmanager.googleapis.com --project=$PROJECT_ID
```

### 2. Create Pub/Sub Infrastructure

```bash
gcloud pubsub topics create feedback-topic --project=$PROJECT_ID
gcloud pubsub subscriptions create positive-sub --topic=feedback-topic --project=$PROJECT_ID
gcloud pubsub subscriptions create negative-sub --topic=feedback-topic --project=$PROJECT_ID
```

### 3. Store Slack Token in Secret Manager

```bash
echo -n "xoxb-YOUR-SLACK-BOT-TOKEN" | gcloud secrets create slack-token \
  --replication-policy="automatic" --data-file=- --project=$PROJECT_ID

PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')

gcloud secrets add-iam-policy-binding slack-token \
  --member=serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com \
  --role=roles/secretmanager.secretAccessor --project=$PROJECT_ID

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com \
  --role=roles/pubsub.subscriber
```

For all deployment commands, see `deploy_commands.md`.

## Testing

Import `Postman_Collection.json` into Postman.

### Positive Feedback

```json
{
  "user_id": "john@example.com",
  "message": "I really love this service. The experience was excellent and very helpful."
}
```
Expected: Slack alert in `#followup` (sentiment score > 0.25)

### Neutral Feedback

```json
{
  "user_id": "maria@example.com",
  "message": "I used the service today and received a response."
}
```
Expected: No Slack alert (sentiment score between -0.25 and 0.25)

### Negative Feedback

```json
{
  "user_id": "alex@example.com",
  "message": "I am very disappointed. The support was slow and the product did not work."
}
```
Expected: Slack alert in `#support` (sentiment score < -0.25)

## Expected Slack Alerts

**Positive feedback** → Message sent to `#followup`:
```
Positive Feedback Alert
User: john@example.com
Message: I really love this service...
```

**Negative feedback** → Message sent to `#support`:
```
Negative Feedback Alert
User: alex@example.com
Message: I am very disappointed...
```

## Important Notes

- Slack bot token is stored in Secret Manager, not hardcoded
- Sentiment classification: score > 0.25 (positive), < -0.25 (negative), otherwise neutral
- Environment variables: PROJECT_ID, TOPIC_ID (default: feedback-topic), SLACK_CHANNEL
- All function code is in Python 3.12

## Submission

Please share this project with:
**parit.sripakdeevong@harbour.space**

Include all files in the project directory.
