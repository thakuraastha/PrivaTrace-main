import boto3
import os
import zipfile
import time
from dotenv import load_dotenv

# THE PRIVATRACE ENTERPRISE PROVISIONER v4.20
# This script deploys the entire Dockerized platform to AWS EC2.
load_dotenv()

def create_deployment_zip():
    """Package the entire project for cloud transfer."""
    zip_path = "privatrace_cloud.zip"
    print("Cloud Porter: Zipping project... 🗳️")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk('.'):
            # Skip hidden files and existing zips
            if any(p in root for p in ['.git', '.gemini', 'node_modules', '__pycache__', 'temp_vault']):
                continue
            for file in files:
                if file.endswith(('.zip', '.pem')): continue
                z.write(os.path.join(root, file))
    return zip_path

def deploy_enterprise():
    """
    Automated Cloud Provisioning: KeyPair + SecGroup + EC2 + S3
    """
    access_key = os.getenv("AWS_ACCESS_KEY")
    secret_key = os.getenv("AWS_SECRET_KEY")
    region = os.getenv("AWS_REGION", "us-east-1")
    bucket_name = os.getenv("AWS_S3_BUCKET")

    if not all([access_key, secret_key, bucket_name]):
        print("Error: Missing AWS Credentials in .env!")
        return

    ec2 = boto3.client('ec2', aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=region)
    s3 = boto3.client('s3', aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=region)

    print(f"Enterprise Provisioner: Starting Cloud Migration to {region}... 🏹☁️")

    # 1. GENERATE KEY PAIR
    key_name = 'PrivaTraceKey'
    try:
        key_pair = ec2.create_key_pair(KeyName=key_name)
        with open('privatrace_key.pem', 'w') as f:
            f.write(key_pair['KeyMaterial'])
        print(f"Enterprise Provisioner: Secret Key Generated -> 'privatrace_key.pem' 🔐")
    except:
        print("Enterprise Provisioner: KeyPair 'PrivaTraceKey' already exists. 🛡️")

    # 2. UPLOAD PROJECT TO S3
    zip_path = create_deployment_zip()
    s3.upload_file(zip_path, bucket_name, 'deploy/privatrace_cloud.zip')
    print(f"Enterprise Provisioner: Project Pushed to S3 -> s3://{bucket_name}/deploy/ 🗳️")

    # 3. CREATE SECURITY GROUP
    sg_name = 'PrivaTraceSecurityGroup'
    try:
        vpc_id = ec2.describe_vpcs()['Vpcs'][0]['VpcId']
        sg = ec2.create_security_group(GroupName=sg_name, Description='PrivaTrace Enterprise Security', VpcId=vpc_id)
        sg_id = sg['GroupId']
        ec2.authorize_security_group_ingress(GroupId=sg_id, IpPermissions=[
            {'IpProtocol': 'tcp', 'FromPort': 22, 'ToPort': 22, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]}, # SSH
            {'IpProtocol': 'tcp', 'FromPort': 3000, 'ToPort': 3000, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]}, # Web UI
            {'IpProtocol': 'tcp', 'FromPort': 8001, 'ToPort': 8001, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]}  # Backend API
        ])
        print(f"Enterprise Provisioner: Security Group Created. 🛡️")
    except:
        sg_id = ec2.describe_security_groups(GroupNames=[sg_name])['SecurityGroups'][0]['GroupId']
        print(f"Enterprise Provisioner: Using Existing Security Group. 🛡️")

    # 4. LAUNCH EC2 INSTANCE (Ubuntu 22.04 LTS)
    # Using t3.medium for enough RAM for OCR/AI
    print("Enterprise Provisioner: Provisioning Cloud Server... 🏗️ server")
    
    with open('cloud/cloud_init.sh', 'r') as f:
        user_data = f.read()
        # Inject the bucket name into user data
        user_data = f"# BUCKET={bucket_name}\n" + user_data

    instance = ec2.run_instances(
        ImageId='ami-04b70fa74e45c3917', # Ubuntu 22.04 LTS in us-east-1
        InstanceType='t3.medium',
        KeyName=key_name,
        SecurityGroupIds=[sg_id],
        MinCount=1, MaxCount=1,
        UserData=user_data,
        TagSpecifications=[{'ResourceType': 'instance', 'Tags': [{'Key': 'Name', 'Value': 'PrivaTraceEnterprise'}]}]
    )

    instance_id = instance['Instances'][0]['InstanceId']
    print(f"Enterprise Provisioner: Instance {instance_id} is launching... 🚀")
    
    # Wait for Public IP
    time.sleep(10)
    pub_ip = ec2.describe_instances(InstanceIds=[instance_id])['Reservations'][0]['Instances'][0].get('PublicIpAddress', 'PROVISIONING...')
    
    print("\nCLOUD MIGRATION IN PROGRESS! 🎆🎆🛡️")
    print(f"Public IP: {pub_ip}")
    print(f"Web UI: http://{pub_ip}:3000")
    print("-" * 40)
    print("Wait 5-10 minutes for Docker to build inside the cloud server.")
    print(f"Log into your server: ssh -i 'privatrace_key.pem' ubuntu@{pub_ip}")

if __name__ == "__main__":
    deploy_enterprise()
