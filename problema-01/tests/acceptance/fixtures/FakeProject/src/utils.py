import os
import sys


def get_env(key):
    return os.environ.get(key, "")


def upload_to_s3(bucket, key, data):
    client = boto3.client("s3")
    client.put_object(Bucket=bucket, Key=key, Body=data)
