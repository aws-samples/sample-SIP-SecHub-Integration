#!/bin/bash
set -e

echo "🚀 Deploying SIP-SecurityHub-Mapping with CDK..."

# Create and activate virtual environment
echo "📦 Setting up Python environment..."
make venv
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
make install

# Install CDK dependencies
echo "🔧 Installing CDK dependencies..."
cd cdk && npm install && cd ..

# Set AWS environment variables for CDK
export CDK_DEFAULT_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export CDK_DEFAULT_REGION=$(aws configure get region || echo "us-east-1")

# Enable Security Hub if not already enabled
echo "🔒 Checking Security Hub status..."
if ! aws securityhub describe-hub --region $CDK_DEFAULT_REGION >/dev/null 2>&1; then
    echo "📋 Enabling Security Hub..."
    aws securityhub enable-security-hub --region $CDK_DEFAULT_REGION
    echo "✅ Security Hub enabled successfully"
else
    echo "✅ Security Hub already enabled"
fi

# Bootstrap CDK (if needed)
echo "🏗️  Bootstrapping CDK..."
npx cdk bootstrap aws://$CDK_DEFAULT_ACCOUNT/$CDK_DEFAULT_REGION

# Deploy the stack
echo "🚀 Deploying stack..."
npx cdk deploy --require-approval never

echo "✅ Deployment complete!"
echo "📊 Check CloudFormation outputs for bucket names and Lambda function details."