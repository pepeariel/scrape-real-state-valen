"""S3 upload helper."""

import logging
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError

log = logging.getLogger(__name__)


def get_client(aws_access_key_id: str = None, aws_secret_access_key: str = None,
               region: str = "us-east-1"):
    return boto3.client(
        "s3",
        aws_access_key_id=aws_access_key_id,
        aws_secret_access_key=aws_secret_access_key,
        region_name=region,
    )


def upload_file(client, local_path: Path, bucket: str, s3_key: str) -> bool:
    try:
        client.upload_file(str(local_path), bucket, s3_key)
        log.info("Uploaded %s → s3://%s/%s", local_path.name, bucket, s3_key)
        return True
    except (BotoCoreError, ClientError) as e:
        log.error("S3 upload failed for %s: %s", local_path.name, e)
        return False
