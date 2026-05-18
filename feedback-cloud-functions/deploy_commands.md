# Deployment Commands

Set these before running commands:
```bash
export PROJECT_ID="your-project-id"
export REGION="us-central1"
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')
```

## 1. Enable APIs

```bash
gcloud services enable pubsub.googleapis.com cloudfunctions.googleapis.com \
  cloudbuild.googleapis.com logging.googleapis.com language.googleapis.com \
  secretmanager.googleapis.com --project=$PROJECT_ID
```

## 2. Create Pub/Sub Infrastructure

```bash
gcloud pubsub topics create feedback-topic --project=$PROJECT_ID
gcloud pubsub subscriptions create positive-sub --topic=feedback-topic --project=$PROJECT_ID
gcloud pubsub subscriptions create negative-sub --topic=feedback-topic --project=$PROJECT_ID
```

## 3. Set Up Secret Manager

```bash
echo -n "xoxb-YOUR-SLACK-BOT-TOKEN" | gcloud secrets create slack-token \
  --replication-policy="automatic" --data-file=- --project=$PROJECT_ID

gcloud secrets add-iam-policy-binding slack-token \
  --member=serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com \
  --role=roles/secretmanager.secretAccessor --project=$PROJECT_ID

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com \
  --role=roles/pubsub.subscriber
```

## 4. Deploy Publisher Function (HTTP)

```bash
gcloud functions deploy publish-feedback \
  --gen2 --runtime python3.12 --trigger-http --allow-unauthenticated \
  --entry-point publish_feedback --source ./publisher \
  --region=$REGION --project=$PROJECT_ID \
  --set-env-vars PROJECT_ID=$PROJECT_ID,TOPIC_ID=feedback-topic
```

## 5. Deploy Positive Processor (Pub/Sub)

```bash
gcloud functions deploy process-positive-feedback \
  --gen2 --runtime python3.12 --trigger-topic feedback-topic \
  --entry-point process_positive_feedback --source ./positive_processor \
  --region=$REGION --project=$PROJECT_ID \
  --set-env-vars PROJECT_ID=$PROJECT_ID,SLACK_CHANNEL=followup
```

## 6. Deploy Negative Processor (Pub/Sub)

```bash
gcloud functions deploy process-negative-feedback \
  --gen2 --runtime python3.12 --trigger-topic feedback-topic \
  --entry-point process_negative_feedback --source ./negative_processor \
  --region=$REGION --project=$PROJECT_ID \
  --set-env-vars PROJECT_ID=$PROJECT_ID,SLACK_CHANNEL=support
```

## View Logs

```bash
gcloud functions logs read publish-feedback --limit 20 --gen2 --project=$PROJECT_ID
gcloud functions logs read process-positive-feedback --limit 20 --gen2 --project=$PROJECT_ID
gcloud functions logs read process-negative-feedback --limit 20 --gen2 --project=$PROJECT_ID
```

## Get Publisher URL

```bash
gcloud functions describe publish-feedback --gen2 --region=$REGION \
  --project=$PROJECT_ID --format='value(serviceConfig.uri)'
```

## Cleanup

```bash
gcloud functions delete publish-feedback --gen2 --project=$PROJECT_ID --quiet
gcloud functions delete process-positive-feedback --gen2 --project=$PROJECT_ID --quiet
gcloud functions delete process-negative-feedback --gen2 --project=$PROJECT_ID --quiet
gcloud pubsub subscriptions delete positive-sub --project=$PROJECT_ID --quiet
gcloud pubsub subscriptions delete negative-sub --project=$PROJECT_ID --quiet
gcloud pubsub topics delete feedback-topic --project=$PROJECT_ID --quiet
gcloud secrets delete slack-token --project=$PROJECT_ID --quiet
```
