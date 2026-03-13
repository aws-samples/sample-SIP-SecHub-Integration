#!/usr/bin/env python3
"""
Script to validate S3 bucket security configurations for SIP-SecurityHub-Mapping.
"""

import boto3
import json
import sys
from typing import Dict, List, Any


class S3SecurityValidator:
    """Validates S3 bucket security configurations."""
    
    def __init__(self):
        self.s3_client = boto3.client('s3')
        
    def validate_bucket(self, bucket_name: str) -> Dict[str, Any]:
        """Validate a single bucket's security configuration."""
        results = {
            'bucket_name': bucket_name,
            'encryption': False,
            'public_access_blocked': False,
            'versioning_enabled': False,
            'access_logging': False,
            'ssl_enforced': False,
            'issues': []
        }
        
        try:
            # Check encryption
            try:
                encryption = self.s3_client.get_bucket_encryption(Bucket=bucket_name)
                results['encryption'] = True
            except self.s3_client.exceptions.ClientError as e:
                if e.response['Error']['Code'] != 'ServerSideEncryptionConfigurationNotFoundError':
                    raise
                results['issues'].append('Server-side encryption not configured')
            
            # Check public access block
            try:
                pab = self.s3_client.get_public_access_block(Bucket=bucket_name)
                config = pab['PublicAccessBlockConfiguration']
                if all([
                    config.get('BlockPublicAcls', False),
                    config.get('BlockPublicPolicy', False),
                    config.get('IgnorePublicAcls', False),
                    config.get('RestrictPublicBuckets', False)
                ]):
                    results['public_access_blocked'] = True
                else:
                    results['issues'].append('Public access not fully blocked')
            except self.s3_client.exceptions.ClientError:
                results['issues'].append('Public access block not configured')
            
            # Check versioning
            try:
                versioning = self.s3_client.get_bucket_versioning(Bucket=bucket_name)
                if versioning.get('Status') == 'Enabled':
                    results['versioning_enabled'] = True
                else:
                    results['issues'].append('Versioning not enabled')
            except self.s3_client.exceptions.ClientError:
                results['issues'].append('Could not check versioning status')
            
            # Check access logging
            try:
                logging = self.s3_client.get_bucket_logging(Bucket=bucket_name)
                if 'LoggingEnabled' in logging:
                    results['access_logging'] = True
                else:
                    results['issues'].append('Access logging not configured')
            except self.s3_client.exceptions.ClientError:
                results['issues'].append('Could not check access logging')
            
            # Check bucket policy for SSL enforcement
            try:
                policy = self.s3_client.get_bucket_policy(Bucket=bucket_name)
                policy_doc = json.loads(policy['Policy'])
                ssl_enforced = any(
                    stmt.get('Effect') == 'Deny' and
                    'aws:SecureTransport' in str(stmt.get('Condition', {}))
                    for stmt in policy_doc.get('Statement', [])
                )
                results['ssl_enforced'] = ssl_enforced
                if not ssl_enforced:
                    results['issues'].append('SSL/HTTPS not enforced via bucket policy')
            except self.s3_client.exceptions.ClientError:
                results['issues'].append('No bucket policy found - SSL enforcement not configured')
                
        except Exception as e:
            results['issues'].append(f'Error validating bucket: {str(e)}')
            
        return results
    
    def validate_buckets(self, bucket_names: List[str]) -> Dict[str, Any]:
        """Validate multiple buckets."""
        results = {
            'buckets': {},
            'overall_compliant': True,
            'summary': {
                'total_buckets': len(bucket_names),
                'compliant_buckets': 0,
                'total_issues': 0
            }
        }
        
        for bucket_name in bucket_names:
            bucket_result = self.validate_bucket(bucket_name)
            results['buckets'][bucket_name] = bucket_result
            
            # Check if bucket is compliant
            is_compliant = (
                bucket_result['encryption'] and
                bucket_result['public_access_blocked'] and
                bucket_result['versioning_enabled'] and
                len(bucket_result['issues']) == 0
            )
            
            if is_compliant:
                results['summary']['compliant_buckets'] += 1
            else:
                results['overall_compliant'] = False
            
            results['summary']['total_issues'] += len(bucket_result['issues'])
        
        return results


def main():
    """Main function to validate bucket security."""
    if len(sys.argv) < 2:
        print("Usage: python validate-bucket-security.py <bucket1> [bucket2] ...")
        sys.exit(1)
    
    bucket_names = sys.argv[1:]
    validator = S3SecurityValidator()
    
    print("🔍 Validating S3 bucket security configurations...")
    print("=" * 60)
    
    results = validator.validate_buckets(bucket_names)
    
    # Print results
    for bucket_name, bucket_result in results['buckets'].items():
        print(f"\n📦 Bucket: {bucket_name}")
        print(f"   ✅ Encryption: {'✓' if bucket_result['encryption'] else '✗'}")
        print(f"   ✅ Public Access Blocked: {'✓' if bucket_result['public_access_blocked'] else '✗'}")
        print(f"   ✅ Versioning: {'✓' if bucket_result['versioning_enabled'] else '✗'}")
        print(f"   ✅ Access Logging: {'✓' if bucket_result['access_logging'] else '✗'}")
        print(f"   ✅ SSL Enforced: {'✓' if bucket_result['ssl_enforced'] else '✗'}")
        
        if bucket_result['issues']:
            print(f"   ⚠️  Issues:")
            for issue in bucket_result['issues']:
                print(f"      - {issue}")
    
    # Print summary
    print("\n" + "=" * 60)
    print("📊 SUMMARY")
    print(f"   Total buckets: {results['summary']['total_buckets']}")
    print(f"   Compliant buckets: {results['summary']['compliant_buckets']}")
    print(f"   Total issues: {results['summary']['total_issues']}")
    print(f"   Overall compliant: {'✅ YES' if results['overall_compliant'] else '❌ NO'}")
    
    if not results['overall_compliant']:
        print("\n⚠️  Please address the issues above before using these buckets.")
        print("   Refer to CUSTOMER-BUCKET-REQUIREMENTS.md for detailed instructions.")
        sys.exit(1)
    else:
        print("\n✅ All buckets meet security requirements!")


if __name__ == "__main__":
    main()