#!/bin/bash
# THE PRIVATRACE SOVEREIGN BOOTSTRAPPER v4.21 (ARM/Graviton Edition)
# This script runs on the ARM EC2 instance to launch the full suite.

set -e

echo "PrivaTrace: Initializing Sovereign ARM Hub... 🏗️🦾🐳"

# 1. Update and Install ARM Foundation
apt-get update -y
apt-get install -y apt-transport-https ca-certificates curl software-properties-common unzip awscli

# 2. Install ARM-Native Docker
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo apt-key add -
add-apt-repository "deb [arch=arm64] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable"
apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io

# 3. Install Docker Compose (ARM Binary)
DOCKER_COMPOSE_VERSION="v2.24.5"
curl -L "https://github.com/docker/compose/releases/download/${DOCKER_COMPOSE_VERSION}/docker-compose-linux-aarch64" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# 4. Start Docker Service
systemctl start docker
systemctl enable docker
usermod -aG docker ubuntu

# 5. FETCH PROJECT FROM S3
# The Bucket name is injected into the metadata by the provisioner
mkdir -p /home/ubuntu/PrivaTrace
cd /home/ubuntu/PrivaTrace

BUCKET_NAME=$(curl -s http://169.254.169.254/latest/user-data | grep 'BUCKET=' | cut -d'=' -f2)
aws s3 cp s3://${BUCKET_NAME}/deploy/privatrace_cloud.zip .

# 6. UNPACK AND ARM-NATIVE BUILD
unzip -o privatrace_cloud.zip
echo "PrivaTrace: Building ARM-native containers... 🦾🚢"
docker-compose up -d --build

echo "PrivaTrace: SUCCESS! Sovereign ARM Hub is now LIVE. 🎆🏙️🌿"
