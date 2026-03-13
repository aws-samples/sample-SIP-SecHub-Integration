# Customer-Managed S3 Bucket Requirements

This document outlines the security requirements and configurations needed when using your own S3 buckets with the SIP-SecurityHub-Mapping application.

## Overview

When setting `UseExistingBuckets=true`, you must ensure your S3 buckets meet the following security requirements to address common AppSec findings.

## Required S3 Bucket Configurations

### 1. Encryption at Rest
**Security Finding**: S3 buckets must have encryption enabled

```json
{
  "Rules": [
    {
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      },
      "BucketKeyEnabled": false
    }
  ]
}
```

**For KMS encryption (recommended):**
```json
{
  "Rules": [
    {
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "aws:kms",
        "KMSMasterKeyID": "arn:aws:kms:region:account:key/key-id"
      },
      "BucketKeyEnabled": true
    }
  ]
}
```

### 2. Public Access Block
**Security Finding**: S3 buckets must block all public access

```json
{
  "BlockPublicAcls": true,
  "BlockPublicPolicy": true,
  "IgnorePublicAcls": true,
  "RestrictPublicBuckets": true
}
```

### 3. Versioning
**Security Finding**: Enable versioning for data protection

```json
{
  "Status": "Enabled"
}
```

### 4. Access Logging (Recommended)
**Security Finding**: Enable access logging for audit trails

```json
{
  "DestinationBucketName": "your-access-logs-bucket",
  "LogFilePrefix": "access-logs/"
}
```

## Required IAM Permissions

### Lambda Execution Role Permissions

The Lambda function requires these permissions on your buckets:

#### For Report Storage Bucket:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:PutObjectAcl"
      ],
      "Resource": "arn:aws:s3:::your-report-bucket/*"
    }
  ]
}
```

#### For Mapping File Bucket:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::your-mapping-bucket",
        "arn:aws:s3:::your-mapping-bucket/*"
      ]
    }
  ]
}
```

#### For KMS-Encrypted Buckets:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "kms:Decrypt",
        "kms:GenerateDataKey"
      ],
      "Resource": "arn:aws:kms:region:account:key/your-kms-key-id"
    }
  ]
}
```

## Bucket Policy Requirements

### Report Storage Bucket Policy
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyInsecureConnections",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": [
        "arn:aws:s3:::your-report-bucket",
        "arn:aws:s3:::your-report-bucket/*"
      ],
      "Condition": {
        "Bool": {
          "aws:SecureTransport": "false"
        }
      }
    },
    {
      "Sid": "AllowLambdaAccess",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::account:role/SecurityHubReportLambdaRole"
      },
      "Action": [
        "s3:PutObject",
        "s3:PutObjectAcl"
      ],
      "Resource": "arn:aws:s3:::your-report-bucket/*"
    }
  ]
}
```

## Security Checklist

Before using your own buckets, ensure:

- [ ] **Encryption**: Server-side encryption is enabled (AES256 or KMS)
- [ ] **Public Access**: All public access is blocked
- [ ] **Versioning**: Object versioning is enabled
- [ ] **Access Logging**: Access logging is configured (recommended)
- [ ] **Secure Transport**: Bucket policy enforces HTTPS-only access
- [ ] **IAM Permissions**: Lambda role has minimum required permissions
- [ ] **KMS Permissions**: If using KMS, Lambda role can decrypt/encrypt
- [ ] **Lifecycle Policies**: Configure retention policies for cost optimization

## Deployment with Customer Buckets

When deploying with existing buckets:

```bash
aws cloudformation deploy \
  --template-file template-secure.yaml \
  --stack-name sip-security-hub-mapping \
  --parameter-overrides \
    UseExistingBuckets=true \
    S3BucketName=your-existing-report-bucket \
    MappingBucketName=your-existing-mapping-bucket \
    CodeS3Bucket=your-existing-code-bucket \
    KMSKeyId=your-kms-key-id \
  --capabilities CAPABILITY_IAM
```

## Common Security Findings Addressed

1. **S3.1**: S3 buckets should have server-side encryption enabled
2. **S3.2**: S3 buckets should not allow public access
3. **S3.3**: S3 buckets should have versioning enabled
4. **S3.4**: S3 buckets should have access logging enabled
5. **S3.5**: S3 buckets should require SSL requests
6. **S3.8**: S3 buckets should have lifecycle policies configured

## Monitoring and Compliance

Consider implementing:
- CloudTrail logging for API calls
- Config rules for compliance monitoring
- CloudWatch alarms for unusual access patterns
- Regular access reviews and permission audits