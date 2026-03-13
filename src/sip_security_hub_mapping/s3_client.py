"""S3 client for file operations."""

import json
import logging
from typing import Dict, Any

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class S3Client:
    """Client for interacting with AWS S3."""
    
    def __init__(self):
        self.client = boto3.client(
            "s3",
            config=boto3.session.Config(
                signature_version='s3v4'
            )
        )
    
    def get_json_object(self, bucket: str, key: str) -> Dict[str, Any]:
        """Retrieve and parse JSON object from S3."""
        try:
            response = self.client.get_object(Bucket=bucket, Key=key)
            content = response["Body"].read().decode("utf-8")
            data = json.loads(content)
            logger.info("Successfully retrieved JSON from S3", extra={"bucket": bucket, "key": key})
            return data
        except ClientError as e:
            logger.error(f"Error retrieving JSON from S3: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON from S3: {e}")
            raise
    
    def put_json_object(self, bucket: str, key: str, data: Any) -> None:
        """Upload JSON data to S3 with security headers."""
        try:
            self.client.put_object(
                Bucket=bucket,
                Key=key,
                Body=json.dumps(data, indent=2),
                ContentType="application/json",
                ServerSideEncryption="AES256"
            )
            logger.info("Successfully uploaded JSON to S3", extra={"bucket": bucket, "key": key})
        except ClientError as e:
            logger.error(f"Error uploading JSON to S3: {e}")
            raise