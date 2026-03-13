"""
CDK Stack for SIP Security Hub Mapping Application
"""
import os
import time
from pathlib import Path
from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_lambda as _lambda,
    aws_s3 as s3,
    aws_iam as iam,
    aws_logs as logs,
)
from constructs import Construct


class SipSecurityHubStack(Stack):
    """CDK Stack for SIP Security Hub Mapping"""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Generate unique suffix for bucket names using timestamp
        unique_suffix = str(int(time.time()))
        
        # Create S3 buckets with proper security settings
        self.create_s3_buckets(unique_suffix)
        
        # Create Lambda function
        self.create_lambda_function()
        
        # Create outputs
        self.create_outputs()

    def create_s3_buckets(self, suffix: str) -> None:
        """Create S3 buckets with security best practices"""
        
        # Access logs bucket (must be created first)
        self.access_logs_bucket = s3.Bucket(
            self,
            "AccessLogsBucket",
            bucket_name=f"sip-security-hub-access-logs-{suffix}",
            encryption=s3.BucketEncryption.S3_MANAGED,
            versioned=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,  # For demo purposes
            auto_delete_objects=True,  # For demo purposes
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="DeleteOldLogs",
                    enabled=True,
                    expiration=Duration.days(90)
                )
            ]
        )

        # Reports bucket
        self.reports_bucket = s3.Bucket(
            self,
            "ReportsBucket",
            bucket_name=f"sip-security-hub-reports-{suffix}",
            encryption=s3.BucketEncryption.S3_MANAGED,
            versioned=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,  # For demo purposes
            auto_delete_objects=True,  # For demo purposes
            server_access_logs_bucket=self.access_logs_bucket,
            server_access_logs_prefix="security-hub-reports/"
        )

        # Mapping bucket
        self.mapping_bucket = s3.Bucket(
            self,
            "MappingBucket",
            bucket_name=f"sip-security-hub-mapping-{suffix}",
            encryption=s3.BucketEncryption.S3_MANAGED,
            versioned=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,  # For demo purposes
            auto_delete_objects=True,  # For demo purposes
            server_access_logs_bucket=self.access_logs_bucket,
            server_access_logs_prefix="sip-mapping/"
        )

        # Upload SIP mapping file to mapping bucket
        from aws_cdk import aws_s3_deployment as s3deploy
        
        # Get the path to the mapping file
        mapping_file_path = Path(__file__).parent.parent / "src" / "sip-sechub-mapping.json"
        
        s3deploy.BucketDeployment(
            self,
            "DeploySipMapping",
            sources=[s3deploy.Source.asset(str(mapping_file_path.parent), exclude=["**", "!sip-sechub-mapping.json"])],
            destination_bucket=self.mapping_bucket,
            destination_key_prefix="",
        )

    def create_lambda_function(self) -> None:
        """Create Lambda function with proper IAM permissions"""
        
        # Create Lambda execution role
        lambda_role = iam.Role(
            self,
            "LambdaExecutionRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole")
            ]
        )

        # Add Security Hub permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["securityhub:GetFindings"],
                resources=["*"]
            )
        )

        # Add S3 permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["s3:PutObject", "s3:PutObjectAcl"],
                resources=[f"{self.reports_bucket.bucket_arn}/*"]
            )
        )

        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["s3:GetObject", "s3:ListBucket"],
                resources=[
                    f"{self.mapping_bucket.bucket_arn}/*",
                    self.mapping_bucket.bucket_arn
                ]
            )
        )

        # Get the path to Lambda source code
        lambda_source_path = Path(__file__).parent.parent / "src"

        # Create Lambda function
        self.lambda_function = _lambda.Function(
            self,
            "SecurityHubReportGenerator",
            function_name="security-hub-report-generator",
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler="lambda_function.lambda_handler",
            code=_lambda.Code.from_asset(str(lambda_source_path)),
            role=lambda_role,
            timeout=Duration.minutes(15),
            memory_size=512,
            environment={
                "S3_BUCKET_NAME": self.reports_bucket.bucket_name,
                "S3_FOLDER_NAME": "security-hub-reports",
                "MAPPING_BUCKET": self.mapping_bucket.bucket_name,
                "MAPPING_FILE": "sip-sechub-mapping.json"
            },
            log_retention=logs.RetentionDays.ONE_MONTH
        )

    def create_outputs(self) -> None:
        """Create CloudFormation outputs"""
        
        CfnOutput(
            self,
            "LambdaFunctionArn",
            value=self.lambda_function.function_arn,
            description="ARN of the Lambda function"
        )

        CfnOutput(
            self,
            "ReportsBucketName",
            value=self.reports_bucket.bucket_name,
            description="Name of the S3 bucket storing the reports"
        )

        CfnOutput(
            self,
            "MappingBucketName",
            value=self.mapping_bucket.bucket_name,
            description="Name of the S3 bucket storing the SIP-SecurityHub mapping file"
        )

        CfnOutput(
            self,
            "ReportsS3Path",
            value=f"s3://{self.reports_bucket.bucket_name}/security-hub-reports/",
            description="Path to the reports folder in S3"
        )

        CfnOutput(
            self,
            "AccessLogsBucketName",
            value=self.access_logs_bucket.bucket_name,
            description="Name of the S3 bucket storing access logs"
        )
