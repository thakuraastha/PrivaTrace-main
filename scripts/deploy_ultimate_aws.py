import boto3
import os
import zipfile
import time
import json
from dotenv import load_dotenv

# THE PRIVATRACE SOVEREIGN ARCHITECT v4.28 (Permanent Static Edition)
# This script builds a Custom VPC + Subnet + ARM (Graviton) EC2 + PERSISTENT Static EIP.
load_dotenv()

def create_deployment_zip():
    zip_path = "privatrace_cloud.zip"
    print("Sovereign Architect: Zipping project for cloud transfer... 🗳️")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk('.'):
            if any(p in root for p in ['.git', '.gemini', 'node_modules', '__pycache__', 'temp_vault']):
                continue
            for file in files:
                if file.endswith(('.zip', '.pem')): continue
                z.write(os.path.join(root, file))
    return zip_path

def deploy_ultimate():
    access_key = os.getenv("AWS_ACCESS_KEY")
    secret_key = os.getenv("AWS_SECRET_KEY")
    region = os.getenv("AWS_REGION", "us-east-1")
    bucket_name = os.getenv("AWS_S3_BUCKET")

    if not all([access_key, secret_key, bucket_name]):
        print("Error: Missing AWS Credentials in .env!")
        return

    ec2 = boto3.client('ec2', aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=region)
    ec2_resource = boto3.resource('ec2', aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=region)
    s3 = boto3.client('s3', aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=region)

    print(f"Sovereign Architect: Building Persistent Global Hub in {region}... 🏹☁️🏙️📍")

    # 1. KEY PAIR
    key_name = 'PrivaTraceSovereignKey'
    try:
        key_pair = ec2.create_key_pair(KeyName=key_name)
        with open('privatrace_sovereign.pem', 'w', encoding='utf-8') as f:
            f.write(key_pair['KeyMaterial'])
        print(f"Sovereign Architect: Secret Key Ready 🔐")
    except: pass

    # 2. VPC
    vpcs = ec2.describe_vpcs(Filters=[{'Name': 'tag:Name', 'Values': ['PrivaTrace-Sovereign-VPC']}])['Vpcs']
    if vpcs: vpc_id = vpcs[0]['VpcId']
    else:
        vpc = ec2.create_vpc(CidrBlock='10.0.0.0/16')
        vpc_id = vpc['Vpc']['VpcId']
        ec2.create_tags(Resources=[vpc_id], Tags=[{'Key': 'Name', 'Value': 'PrivaTrace-Sovereign-VPC'}])

    # 3. SUBNET
    subnets = ec2.describe_subnets(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}, {'Name': 'tag:Name', 'Values': ['PrivaTrace-Public-Subnet']}])['Subnets']
    if subnets: subnet_id = subnets[0]['SubnetId']
    else:
        subnet = ec2.create_subnet(CidrBlock='10.0.1.0/24', VpcId=vpc_id)
        subnet_id = subnet['Subnet']['SubnetId']
        ec2.create_tags(Resources=[subnet_id], Tags=[{'Key': 'Name', 'Value': 'PrivaTrace-Public-Subnet'}])

    # 4. GATEWAY & ROUTES
    try:
        igws = ec2.describe_internet_gateways(Filters=[{'Name': 'attachment.vpc-id', 'Values': [vpc_id]}])['InternetGateways']
        if not igws:
            igw = ec2.create_internet_gateway()
            igw_id = igw['InternetGateway']['InternetGatewayId']
            ec2.attach_internet_gateway(InternetGatewayId=igw_id, VpcId=vpc_id)
        else: igw_id = igws[0]['InternetGatewayId']
        
        rts = ec2.describe_route_tables(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}])['RouteTables']
        rt_id = rts[0]['RouteTableId']
        ec2.create_route(RouteTableId=rt_id, DestinationCidrBlock='0.0.0.0/0', GatewayId=igw_id)
        ec2.associate_route_table(RouteTableId=rt_id, SubnetId=subnet_id)
    except: pass

    # 5. SECURITY GROUP (Caddy SSL Ports)
    try:
        sg_id = ec2.describe_security_groups(Filters=[{'Name': 'group-name', 'Values': ['CaddySecurityGroup_v424']}])['SecurityGroups'][0]['GroupId']
    except:
        sg = ec2.create_security_group(GroupName='CaddySecurityGroup_v424', Description='PrivaTrace SSL Security', VpcId=vpc_id)
        sg_id = sg['GroupId']
        ec2.authorize_security_group_ingress(GroupId=sg_id, IpPermissions=[
            {'IpProtocol': 'tcp', 'FromPort': 22, 'ToPort': 22, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]},
            {'IpProtocol': 'tcp', 'FromPort': 80, 'ToPort': 80, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]},
            {'IpProtocol': 'tcp', 'FromPort': 443, 'ToPort': 443, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]}
        ])

    # 6. PUSH PROJECT
    zip_path = create_deployment_zip()
    s3.upload_file(zip_path, bucket_name, 'deploy/privatrace_cloud.zip')
    
    # 7. LAUNCH ARM64
    images = ec2.describe_images(Filters=[{'Name': 'name', 'Values': ['ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-arm64-server-*']}, {'Name': 'state', 'Values': ['available']}], Owners=['099720109477'])
    ami_id = sorted(images['Images'], key=lambda x: x['CreationDate'], reverse=True)[0]['ImageId']

    with open('cloud/arm_cloud_init.sh', 'r', encoding='utf-8') as f:
        cloud_script = f.read()
        # Inject bucket name AFTER the shebang
        user_data = cloud_script.replace("#!/bin/bash", f"#!/bin/bash\n# BUCKET={bucket_name}")

    instance = ec2_resource.create_instances(
        ImageId=ami_id, InstanceType='t4g.medium', KeyName=key_name, SecurityGroupIds=[sg_id], SubnetId=subnet_id, MinCount=1, MaxCount=1, UserData=user_data,
        TagSpecifications=[{'ResourceType': 'instance', 'Tags': [{'Key': 'Name', 'Value': 'PrivaTrace-ARM-Hub'}]}]
    )[0]
    
    print(f"Sovereign Architect: Launching Server {instance.id}... 🚀")

    # 8. PERMANENT STATIC IP (SMART DISCOVERY)
    print("Sovereign Architect: Scouting for Persistent Global Hub IP... 🗺️📍")
    eips = ec2.describe_addresses(Filters=[{'Name': 'tag:Name', 'Values': ['PrivaTrace-Sovereign-EIP']}])['Addresses']
    
    if eips:
        alloc_id = eips[0]['AllocationId']
        static_ip = eips[0]['PublicIp']
        print(f"Sovereign Architect: Persistent IP Found! Reusing -> {static_ip} ⚓")
    else:
        print("Sovereign Architect: Allocating New Persistent IP... 🔒📍")
        alloc = ec2.allocate_address(Domain='vpc')
        alloc_id = alloc['AllocationId']
        static_ip = alloc['PublicIp']
        ec2.create_tags(Resources=[alloc_id], Tags=[{'Key': 'Name', 'Value': 'PrivaTrace-Sovereign-EIP'}])

    print("Sovereign Architect: Waiting for binding... ⚓")
    instance.wait_until_running()
    ec2.associate_address(InstanceId=instance.id, AllocationId=alloc_id)

    print("\nPERMANENT SOVEREIGN HUB ACTIVATED! 🎆🎆🏙️🏙️🛡️🔐⚓📍")
    print("-" * 40)
    print(f"STATIC PUBLIC IP: {static_ip}")
    print(f"GODADDY ACTION: Point privatrace.kapila.co.in to {static_ip}")
    print(f"FINAL DESTINATION: https://privatrace.kapila.co.in")
    print("-" * 40)
    print("Wait 15 minutes for the ARM + Caddy Build Sequence.")
    print(f"SSH: ssh -i 'privatrace_sovereign.pem' ubuntu@{static_ip}")

if __name__ == "__main__":
    deploy_ultimate()
