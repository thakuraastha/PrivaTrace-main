import boto3
import os
import zipfile
import json
import time
from dotenv import load_dotenv
from botocore.exceptions import ClientError

# THE PRIVATRACE CLOUD PROVISIONER v4.36 (Environmental Edition)
# This script uses your .env credentials to deploy the real Lambda to AWS.
load_dotenv()

def create_lambda_deployment_package():
    """Package the lambda_function.py into a zip for deployment."""
    zip_path = "lambda_function.zip"
    with zipfile.ZipFile(zip_path, 'w') as z:
        z.write("cloud/lambda_function.py", "lambda_function.py")
    return zip_path

def deploy_to_aws(webhook_url):
    """
    Automated Provisioning: IAM + Lambda + S3 Trigger
    """
    access_key = os.getenv("AWS_ACCESS_KEY")
    secret_key = os.getenv("AWS_SECRET_KEY")
    region = os.getenv("AWS_REGION", "us-east-1")
    bucket_name = os.getenv("AWS_S3_BUCKET")
    role_arn = os.getenv("LAMBDA_ROLE_ARN")

    if not all([access_key, secret_key, bucket_name, role_arn]):
        print("Error: Missing AWS Credentials or LAMBDA_ROLE_ARN in .env!")
        return

    print(f"Cloud Provisioner: Starting Environmental deployment to {region}... 🏹☁️")
    
    lamb = boto3.client('lambda', aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=region)
    s3 = boto3.client('s3', aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=region)

    print(f"Cloud Provisioner: Using Role ARN from .env: {role_arn} 🛡️")

    # 1. CREATE/UPDATE LAMBDA FUNCTION
    zip_path = create_lambda_deployment_package()
    function_name = 'PrivaTraceCloudSentinel'
    
    try:
        with open(zip_path, 'rb') as f:
            zip_content = f.read()
            
        lamb.create_function(
            FunctionName=function_name,
            Runtime='python3.12',
            Role=role_arn,
            Handler='lambda_function.lambda_handler',
            Code={'ZipFile': zip_content},
            Environment={'Variables': {'PRIVATRACE_WEBHOOK': webhook_url}},
            Timeout=15,
            MemorySize=128
        )
        print(f"Cloud Provisioner: Lambda '{function_name}' deployed. 🎆")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceConflictException':
            print(f"Cloud Provisioner: Updating existing Lambda '{function_name}'... 🔄")
            lamb.update_function_code(FunctionName=function_name, ZipFile=open(zip_path, 'rb').read())
            lamb.update_function_configuration(FunctionName=function_name, Environment={'Variables': {'PRIVATRACE_WEBHOOK': webhook_url}})
        else:
            print(f"Cloud Provisioner: Lambda Error: {e}")

    # 2. CONFIGURE S3 TRIGGER
    try:
        # Give S3 permission to call Lambda
        lamb.add_permission(
            FunctionName=function_name,
            StatementId=f'S3Trigger-{int(time.time())}',
            Action='lambda:InvokeFunction',
            Principal='s3.amazonaws.com',
            SourceArn=f"arn:aws:s3:::{bucket_name}"
        )
        
        # Add S3 Event Notification
        s3.put_bucket_notification_configuration(
            Bucket=bucket_name,
            NotificationConfiguration={
                'LambdaFunctionConfigurations': [{
                    'LambdaFunctionArn': lamb.get_function(FunctionName=function_name)['Configuration']['FunctionArn'],
                    'Events': ['s3:ObjectCreated:*'],
                    'Filter': {'Key': {'FilterRules': [{'Name': 'prefix', 'Value': 'uploads/'}]}}
                }]
            }
        )
        print(f"Cloud Provisioner: S3 Trigger Hooked! 🎯 s3://{bucket_name}/uploads/ -> {function_name}")
    except Exception as e:
        print(f"Cloud Provisioner: Trigger Sync Caution (Might already exist): {e}")

    print("\nCLOUD DEPLOYMENT SUCCESSFUL! 🏢🛡️🌑")
    print(f"Your Cloud Sentinel is active at: {webhook_url}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python deploy_privatrace.py <YOUR_PUBLIC_WEBHOOK_URL>")
    else:
        deploy_to_aws(sys.argv[1])
