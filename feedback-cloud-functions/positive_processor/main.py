import functions_framework
import json
import os
import base64
from typing import Any
from google.cloud import language_v1
from google.cloud import secretmanager
import requests


def get_slack_token(project_id: str, secret_name: str = "slack-token") -> str:
    """
    Retrieve Slack token from Secret Manager.
    
    Args:
        project_id: GCP project ID
        secret_name: Name of the secret (default: slack-token)
        
    Returns:
        The secret token value
        
    Raises:
        Exception if secret cannot be retrieved
    """
    try:
        client = secretmanager.SecretManagerServiceClient()
        name = f"projects/{project_id}/secrets/{secret_name}/versions/latest"
        response = client.access_secret_version(request={"name": name})
        secret_string = response.payload.data.decode("UTF-8")
        print(f"INFO: Successfully retrieved secret from Secret Manager: {secret_name}")
        return secret_string
    except Exception as e:
        print(f"ERROR: Failed to retrieve secret {secret_name}: {str(e)}")
        raise


def analyze_sentiment(text: str) -> float:
    """
    Analyze sentiment of text using Google Cloud Natural Language API.
    
    Args:
        text: Text to analyze
        
    Returns:
        Sentiment score (-1.0 to 1.0)
    """
    try:
        client = language_v1.LanguageServiceClient()
        document = language_v1.Document(
            content=text,
            type_=language_v1.Document.Type.PLAIN_TEXT,
            language="en"
        )
        
        sentiment = client.analyze_sentiment(
            request={"document": document}
        ).document_sentiment
        
        score = sentiment.score
        print(f"INFO: Sentiment analysis complete. Score: {score}")
        return score
    except Exception as e:
        print(f"ERROR: Sentiment analysis failed: {str(e)}")
        raise


def send_slack_message(channel: str, message: str, slack_token: str, user_id: str) -> bool:
    """
    Send message to Slack channel.
    
    Args:
        channel: Slack channel name (without #)
        message: Message text
        slack_token: Slack bot token
        user_id: User ID for context
        
    Returns:
        True if successful, False otherwise
    """
    try:
        url = "https://slack.com/api/chat.postMessage"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {slack_token}"
        }
        
        payload = {
            "channel": f"#{channel}",
            "text": f":+1: Positive Feedback from {user_id}",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": ":+1: Positive Feedback Alert"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*User:* {user_id}\n*Message:* {message}"
                    }
                }
            ]
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        
        response_data = response.json()
        if response_data.get("ok"):
            print(f"INFO: Slack message sent successfully to #{channel}")
            return True
        else:
            error = response_data.get("error", "Unknown error")
            print(f"ERROR: Slack API error: {error}")
            return False
    except Exception as e:
        print(f"ERROR: Failed to send Slack message: {str(e)}")
        return False


@functions_framework.cloud_event
def process_positive_feedback(cloud_event) -> None:
    """
    Cloud Function triggered by Pub/Sub to process positive feedback.
    
    Sentiment classification:
    - score > 0.25 = positive
    - score < -0.25 = negative  
    - otherwise = neutral
    
    Args:
        cloud_event: CloudEvent with Pub/Sub message
    """
    # Get environment variables
    project_id = os.environ.get("PROJECT_ID")
    slack_channel = os.environ.get("SLACK_CHANNEL", "followup")
    
    if not project_id:
        print("ERROR: PROJECT_ID environment variable not set")
        return
    
    try:
        # Decode Pub/Sub message
        import base64
        pubsub_message = base64.b64decode(cloud_event.data["message"]["data"]).decode()
        message_data = json.loads(pubsub_message)
        
        user_id = message_data.get("user_id")
        message = message_data.get("message")
        
        print(f"INFO: Processing feedback from {user_id}: {message[:50]}...")
        
        if not user_id or not message:
            print("ERROR: Missing user_id or message in Pub/Sub message")
            return
        
        # Analyze sentiment
        sentiment_score = analyze_sentiment(message)
        
        # Classify sentiment
        if sentiment_score > 0.25:
            print(f"INFO: Feedback classified as POSITIVE (score: {sentiment_score})")
            
            # Get Slack token from Secret Manager
            slack_token = get_slack_token(project_id)
            
            # Send Slack message
            if send_slack_message(slack_channel, message, slack_token, user_id):
                print(f"INFO: Positive feedback alert sent to Slack #{slack_channel}")
            else:
                print(f"ERROR: Failed to send Slack alert to #{slack_channel}")
        else:
            print(f"INFO: Feedback classified as NEUTRAL/NEGATIVE (score: {sentiment_score}). "
                  "No action taken.")
    
    except json.JSONDecodeError as e:
        print(f"ERROR: Failed to parse Pub/Sub message as JSON: {str(e)}")
    except Exception as e:
        print(f"ERROR: Unexpected error in process_positive_feedback: {str(e)}")
