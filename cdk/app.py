#!/usr/bin/env python3
"""
CDK App for SIP Security Hub Mapping
"""
import aws_cdk as cdk
from sip_security_hub_stack import SipSecurityHubStack

app = cdk.App()

# Get environment from context or use defaults
env = cdk.Environment(
    account=app.node.try_get_context("account") or None,
    region=app.node.try_get_context("region") or "us-east-1"
)

# Create the stack
SipSecurityHubStack(
    app, 
    "SipSecurityHubMapping",
    env=env,
    description="SIP Security Hub Mapping - CDK Deployment"
)

app.synth()
