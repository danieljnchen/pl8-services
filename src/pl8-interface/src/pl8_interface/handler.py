import os

import boto3
from aws_lambda_powertools import Logger
from botocore.config import Config
from pl8_base.manager import BasePL8

from pl8_interface.manager import InterfaceManager

logger = Logger()

# Presigned URLs must name the bucket's regional endpoint. With the default
# addressing style ("auto") botocore signs against the global
# <bucket>.s3.amazonaws.com host, which does not route this account-regional
# bucket: uploads get a 307 to s3.<region>.amazonaws.com that a presigned POST
# cannot follow, and downloads get a 400 (credential scope region mismatch).
# "virtual" keeps virtual-hosted style but on the regional host, and
# us_east_1_regional_endpoint does the same should the stack be in us-east-1.
# The region is the function's own (AWS_REGION), the bucket's too; see
# infra/s3.tf.
S3_CONFIG = Config(signature_version="s3v4", s3={
    "addressing_style": "virtual",
    "us_east_1_regional_endpoint": "regional",
})

manager = InterfaceManager(
    BasePL8(
        dynamodb_client=boto3.client("dynamodb"),
        table_name=os.environ["PL8_TABLE_NAME"],
        # The attachment operations sign presigned URLs against this client's
        # credentials, so it must be the function's own role; see
        # infra/lambda.tf.
        s3_client=boto3.client("s3", config=S3_CONFIG),
        bucket_name=os.environ["PL8_BUCKET_NAME"],
        logger=logger,
    ),
    logger,
)


@logger.inject_lambda_context
def lambda_handler(event, context):
    return manager.handle_event(event)
