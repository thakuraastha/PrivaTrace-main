#!/bin/bash
# THE PRIVATRACE CLOUD BOOTSTRAPPER v4.20
# This script runs on the EC2 instance the moment it wakes up.

set -e

echo "PrivaTrace: Starting Cloud Bootstrap... 🏗️🐳"

# 1. Update and Install Foundation
apt-get update -y
apt-get install -y docker.io docker-compose unzip awscli

# 2. Start and Enable Docker
systemctl start docker
systemctl enable docker
usermod -aG docker ubuntu

# 3. Create Project Directory
mkdir -p /home/ubuntu/PrivaTrace
cd /home/ubuntu/PrivaTrace

# 4. FETCH PROJECT FROM S3 (Will be uploaded by the deploy_to_ec2.py script)
# We wait for the file to be present in S3 bucket.
# The bucket name and filename are injected as env variables during deployment.
BUCKET_NAME=$(curl -s http://169.254.169.254/latest/user-data | grep 'BUCKET=' | cut -d'=' -f2)

aws s3 cp s3://${BUCKET_NAME}/deploy/privatrace_cloud.zip .

# 5. UNPACK AND LAUNCH
unzip -o privatrace_cloud.zip
echo "PrivaTrace: Containers are starting up... 🚀🚢"
docker-compose up -d --build

echo "PrivaTrace: SUCCESS! The platform is now LIVE on EC2. 🎇🎆"
