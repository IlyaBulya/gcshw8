import functions_framework
import json
import os
from google.cloud import pubsub_v1
from flask import Request, jsonify


@functions_framework.http
def publish_feedback(request: Request):
    """
    HTTP Cloud Function to receive feedback and publish to Pub/Sub.
    
    Expected JSON body:
    {
        "user_id": "email_username",
        "message": "text"
    }
    
    Args:
        request: The Flask request object
        
    Returns:
        JSON response with status and message_id
    """
    
    # Get environment variables
    project_id = os.environ.get("PROJECT_ID")
    topic_id = os.environ.get("TOPIC_ID", "feedback-topic")
    
    if not project_id:
        print("ERROR: PROJECT_ID environment variable not set")
        return jsonify({
            "status": "error",
            "message": "PROJECT_ID environment variable not configured"
        }), 500
    
    # Validate request method
    if request.method != "POST":
        print(f"ERROR: Invalid HTTP method {request.method}")
        return jsonify({
            "status": "error",
            "message": "Only POST requests are accepted"
        }), 405
    
    # Parse JSON body
    try:
        request_json = request.get_json()
        if not request_json:
            print("ERROR: Request body is empty or not valid JSON")
            return jsonify({
                "status": "error",
                "message": "Request body must be valid JSON"
            }), 400
    except Exception as e:
        print(f"ERROR: Failed to parse JSON: {str(e)}")
        return jsonify({
            "status": "error",
            "message": "Invalid JSON in request body"
        }), 400
    
    # Validate required fields
    user_id = request_json.get("user_id")
    message = request_json.get("message")
    
    if not user_id or not message:
        print(f"ERROR: Missing required fields. Received: {request_json}")
        return jsonify({
            "status": "error",
            "message": "user_id and message are required"
        }), 400
    
    if not isinstance(user_id, str) or not isinstance(message, str):
        print("ERROR: user_id and message must be strings")
        return jsonify({
            "status": "error",
            "message": "user_id and message must be strings"
        }), 400
    
    if not user_id.strip() or not message.strip():
        print("ERROR: user_id and message cannot be empty strings")
        return jsonify({
            "status": "error",
            "message": "user_id and message cannot be empty"
        }), 400
    
    try:
        # Create Pub/Sub client
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(project_id, topic_id)
        
        # Prepare message
        message_json = json.dumps({
            "user_id": user_id.strip(),
            "message": message.strip()
        })
        message_bytes = message_json.encode("utf-8")
        
        # Publish message
        publish_future = publisher.publish(topic_path, message_bytes)
        message_id = publish_future.result()
        
        print(f"INFO: Message published successfully. Message ID: {message_id}, "
              f"User: {user_id}, Topic: {topic_id}")
        
        return jsonify({
            "status": "success",
            "message_id": message_id,
            "user_id": user_id,
            "timestamp": message  # First 50 chars for logging
        }), 200
    
    except Exception as e:
        print(f"ERROR: Failed to publish message: {str(e)}")
        return jsonify({
            "status": "error",
            "message": f"Failed to publish message: {str(e)}"
        }), 500
