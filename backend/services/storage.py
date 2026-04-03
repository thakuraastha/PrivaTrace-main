import os
import boto3
from botocore.exceptions import NoCredentialsError
from dotenv import load_dotenv

load_dotenv()

class StorageService:
    def __init__(self, bucket_name: str = None):
        self.bucket_name = bucket_name or os.getenv("AWS_S3_BUCKET")
        self.s3 = boto3.client(
            "s3",
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY"),
            aws_secret_access_key=os.getenv("AWS_SECRET_KEY"),
            region_name=os.getenv("AWS_REGION")
        )

    def upload_to_s3(self, local_file_path: str, s3_file_name: str) -> bool:
        """
        Upload the file to the specified S3 bucket.
        """
        try:
            self.s3.upload_file(local_file_path, self.bucket_name, s3_file_name)
            return True
        except Exception as e:
            print(f"S3 Upload Error: {str(e)}")
            return False

    def download_from_s3(self, s3_file_name: str, local_file_path: str) -> bool:
        """
        Download a file from S3 to process it locally.
        """
        try:
            self.s3.download_file(self.bucket_name, s3_file_name, local_file_path)
            return True
        except Exception as e:
            print(f"S3 Download Error: {str(e)}")
            return False

    @staticmethod
    def get_redacted_filename(original_filename: str) -> str:
        """
        Apply the 'redacted_' prefix to the file name.
        """
        return f"redacted_{original_filename}"

    def list_s3_files(self, prefix: str = "") -> list:
        """
        List files in S3 for batch processing.
        """
        try:
            response = self.s3.list_objects_v2(Bucket=self.bucket_name, Prefix=prefix)
            return [obj["Key"] for obj in response.get("Contents", [])]
        except Exception as e:
            print(f"S3 Listing Error: {str(e)}")
            return []
