import boto3
from aiobotocore.session import get_session
from contextlib import asynccontextmanager


class S3Client:
    def __init__(self, access_key: str, secret_key: str, endpoint_url: str, bucket_name: str):
        self.config = {
            "endpoint_url": endpoint_url,
            "aws_access_key_id": access_key,
            "aws_secret_access_key": secret_key,
        }
        self.bucket_name = bucket_name

    def get_client(self):
        s3 = boto3.resource('s3', **self.config)
        return s3

    def upload_file(self, file_path: str):
        object_name = file_path.split('/')[-1]
        client = self.get_client()
        client.Bucket(self.bucket_name).upload_file(file_path, object_name)

    def get_file(self, key: str):
        s3 = self.get_client()
        s3_response = s3.Object(
            bucket_name=self.bucket_name,
            key=key
        ).get()
        s3_object_body = s3_response.get('Body')
        return s3_object_body.read()


class S3ClientAsync:
    def __init__(self, access_key: str, secret_key: str, endpoint_url: str, bucket_name: str):
        self.config = {
            "aws_access_key_id": access_key,
            "aws_secret_access_key": secret_key,
            "endpoint_url": endpoint_url
        }
        self.bucket_name = bucket_name
        self.session = get_session()

    @asynccontextmanager
    async def get_client(self):
        async with self.session.create_client("s3", **self.config) as client:
            yield client

    async def upload_file(self, file_path: str):
        object_name = file_path.split('/')[-1]
        async with self.get_client() as client:
            with open(file_path, 'rb') as file:
                await client.put_object(
                    Bucket=self.bucket_name,
                    Key=object_name,
                    Body=file
                )

    async def get_file(self, key: str):
        async with self.get_client() as client:
            resp = await client.get_object(Bucket=self.bucket_name, Key=key)
            async with resp['Body'] as stream:
                content = await stream.read()
                return content
