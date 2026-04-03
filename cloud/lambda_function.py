import json
import os
import urllib3

# THE PRIVATRACE CLOUD SENTINEL (AWS Lambda Source)
# This script triggers your local server whenever a file is uploaded to S3.
http = urllib3.PoolManager()

def lambda_handler(event, context):
    """
    AWS Lambda handler for S3 Put/Post events.
    """
    # 1. Capture the 'Webhook' URL from the Lambda Environment
    # (Provided by the deploy_privatrace.py script)
    WEBHOOK_URL = os.environ.get("PRIVATRACE_WEBHOOK")
    
    if not WEBHOOK_URL:
        return {"statusCode": 500, "body": "Error: Webhook URL not configured."}

    # 2. Extract S3 Bucket and Key details
    for record in event.get('Records', []):
        bucket = record['s3']['bucket']['name']
        key = record['s3']['object']['key']
        
        print(f"Cloud Sentinel: File Detected in S3 -> s3://{bucket}/{key}")
        
        # 3. Notify the PrivaTrace Server
        payload = {
            "bucket": bucket,
            "key": key,
            "source": "AWS_S3_TRIGGER",
            "event_time": record['eventTime']
        }
        
        try:
            response = http.request(
                'POST',
                WEBHOOK_URL,
                body=json.dumps(payload),
                headers={'Content-Type': 'application/json'},
                retries=False,
                timeout=5.0
            )
            print(f"Cloud Sentinel: Notified server at {WEBHOOK_URL}. Status: {response.status}")
        except Exception as e:
            print(f"Cloud Sentinel: Failed to notify server. Error: {str(e)}")

    return {
        "statusCode": 200,
        "body": json.dumps("Cloud Sentinel Signal Sent.")
    }
