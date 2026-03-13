import unittest
from unittest.mock import patch, MagicMock
import json
from lambda_function import lambda_handler
from sip_security_hub_mapping import (
    SecurityHubClient,
    MappingService,
    S3Client,
    ReportGenerator,
    Config,
)

class TestSecurityHubReport(unittest.TestCase):
    def setUp(self):
        self.mock_finding = {
            'Id': 'test-finding-1',
            'Title': 'Test Finding',
            'Description': 'This is a test finding',
            'Severity': {'Label': 'HIGH'},
            'Resources': [{
                'Type': 'AWS::EC2::Instance',
                'Id': 'i-1234567890abcdef0'
            }],
            'CreatedAt': '2023-01-01T00:00:00.000Z',
            'UpdatedAt': '2023-01-01T00:00:00.000Z',
            'Workflow': {
                'Status': 'FAILED'
            },
            'Compliance': {
                'SecurityControlId': 'IAM.1',
                'Status': 'FAILED'
            }
        }
        
        self.mock_finding_2 = {
            'Id': 'test-finding-2',
            'Title': 'Test Finding 2',
            'Description': 'This is another test finding',
            'Severity': {'Label': 'MEDIUM'},
            'Resources': [{
                'Type': 'AWS::EC2::Instance',
                'Id': 'i-0987654321abcdef0'
            }],
            'CreatedAt': '2023-01-01T00:00:00.000Z',
            'UpdatedAt': '2023-01-01T00:00:00.000Z',
            'Workflow': {
                'Status': 'NOTIFIED'
            },
            'Compliance': {
                'SecurityControlId': 'IAM.1',
                'Status': 'PASSED'
            }
        }

        self.mock_finding_no_control = {
            'Id': 'test-finding-3',
            'Title': 'Test Finding No Control',
            'Description': 'This is a test finding without SecurityControlId',
            'Severity': {'Label': 'LOW'},
            'Resources': [{
                'Type': 'AWS::EC2::Instance',
                'Id': 'i-abcdef1234567890'
            }],
            'CreatedAt': '2023-01-01T00:00:00.000Z',
            'UpdatedAt': '2023-01-01T00:00:00.000Z',
            'Workflow': {
                'Status': 'RESOLVED'
            },
            'Compliance': {}
        }

        self.mock_sip_mapping = {
            'IAM-18': ['IAM.1'],
            'IAM-19': ['IAM.4'],
            'IAM-20': ['IAM.5', 'IAM.6', 'IAM.19', 'IAM.9', '']
        }

    @patch('sip_security_hub_mapping.security_hub_client.boto3.client')
    def test_get_security_hub_findings(self, mock_boto3_client):
        # Setup mock
        mock_securityhub = MagicMock()
        mock_paginator = MagicMock()
        mock_paginator.paginate.return_value = [{'Findings': [self.mock_finding]}]
        mock_securityhub.get_paginator.return_value = mock_paginator
        mock_boto3_client.return_value = mock_securityhub
        
        client = SecurityHubClient()
        findings = client.get_findings()
        
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]['Id'], 'test-finding-1')

    @patch('sip_security_hub_mapping.security_hub_client.boto3.client')
    def test_format_findings(self, mock_boto3_client):
        mock_boto3_client.return_value = MagicMock()
        client = SecurityHubClient()
        
        # Test with single finding
        formatted = client.format_findings([self.mock_finding])
        
        self.assertEqual(len(formatted), 1)
        self.assertEqual(formatted[0].security_control_id, 'IAM.1')
        self.assertEqual(len(formatted[0].findings), 1)
        self.assertEqual(formatted[0].findings[0].finding_id, 'test-finding-1')
        self.assertEqual(formatted[0].findings[0].severity, 'HIGH')
        self.assertEqual(formatted[0].findings[0].status, 'FAILED')
        self.assertEqual(formatted[0].findings[0].resource_type, 'AWS::EC2::Instance')
        
        # Verify statistics for single finding
        self.assertEqual(formatted[0].statistics.total_findings, 1)
        self.assertEqual(formatted[0].statistics.failed_findings, 1)
        self.assertEqual(formatted[0].statistics.summary, '1 out of 1 failed')

        # Test with multiple findings for same SecurityControlId
        formatted = client.format_findings([self.mock_finding, self.mock_finding_2])
        
        self.assertEqual(len(formatted), 1)  # Should be consolidated under one SecurityControlId
        self.assertEqual(formatted[0].security_control_id, 'IAM.1')
        self.assertEqual(len(formatted[0].findings), 2)
        self.assertEqual(formatted[0].findings[0].finding_id, 'test-finding-1')
        self.assertEqual(formatted[0].findings[0].status, 'FAILED')
        self.assertEqual(formatted[0].findings[1].finding_id, 'test-finding-2')
        self.assertEqual(formatted[0].findings[1].status, 'PASSED')

        # Verify statistics for multiple findings
        self.assertEqual(formatted[0].statistics.total_findings, 2)
        self.assertEqual(formatted[0].statistics.failed_findings, 1)
        self.assertEqual(formatted[0].statistics.summary, '1 out of 2 failed')

        # Test with finding that has no SecurityControlId
        formatted = client.format_findings([self.mock_finding, self.mock_finding_no_control])
        
        self.assertEqual(len(formatted), 1)  # Should only include the finding with SecurityControlId
        self.assertEqual(formatted[0].security_control_id, 'IAM.1')
        self.assertEqual(len(formatted[0].findings), 1)
        self.assertEqual(formatted[0].findings[0].finding_id, 'test-finding-1')

        # Verify statistics exclude findings without SecurityControlId
        self.assertEqual(formatted[0].statistics.total_findings, 1)
        self.assertEqual(formatted[0].statistics.failed_findings, 1)
        self.assertEqual(formatted[0].statistics.summary, '1 out of 1 failed')

    @patch('sip_security_hub_mapping.s3_client.boto3.client')
    def test_process_sip_mapping(self, mock_boto3_client):
        # Setup mock
        mock_s3 = MagicMock()
        mock_boto3_client.return_value = mock_s3
        
        # Mock S3 response
        mock_response = {
            'Body': MagicMock()
        }
        mock_response['Body'].read.return_value = json.dumps(self.mock_sip_mapping).encode('utf-8')
        mock_s3.get_object.return_value = mock_response
        
        s3_client = S3Client()
        mapping_service = MappingService(s3_client)
        result = mapping_service.load_sip_mapping('test-mapping-bucket', 'sip-sechub-mapping.json')
        
        # Verify results
        self.assertEqual(result, self.mock_sip_mapping)
        mock_s3.get_object.assert_called_once_with(
            Bucket='test-mapping-bucket',
            Key='sip-sechub-mapping.json'
        )

    @patch('sip_security_hub_mapping.s3_client.boto3.client')
    def test_map_questions_to_findings(self, mock_boto3_client):
        from sip_security_hub_mapping.models import SecurityControlReport, FindingStatistics
        
        mock_boto3_client.return_value = MagicMock()
        s3_client = S3Client()
        mapping_service = MappingService(s3_client)
        
        # Setup test data using the new models
        formatted_findings = [
            SecurityControlReport(
                security_control_id='IAM.1',
                findings=[],
                statistics=FindingStatistics(
                    title='Test Finding',
                    total_findings=2,
                    failed_findings=1,
                    summary='1 out of 2 failed'
                )
            ),
            SecurityControlReport(
                security_control_id='IAM.4',
                findings=[],
                statistics=FindingStatistics(
                    title='Test Finding 2',
                    total_findings=3,
                    failed_findings=2,
                    summary='2 out of 3 failed'
                )
            )
        ]
        
        # Test the mapping function
        mapping = mapping_service.map_sip_to_findings(self.mock_sip_mapping, formatted_findings)
        
        # Verify results
        self.assertIn('IAM-18', mapping)
        self.assertEqual(len(mapping['IAM-18']), 1)
        self.assertEqual(mapping['IAM-18'][0].sec_hub_id, 'IAM.1')
        self.assertEqual(mapping['IAM-18'][0].statistics.total_findings, 2)
        
        self.assertIn('IAM-19', mapping)
        self.assertEqual(len(mapping['IAM-19']), 1)
        self.assertEqual(mapping['IAM-19'][0].sec_hub_id, 'IAM.4')
        self.assertEqual(mapping['IAM-19'][0].statistics.failed_findings, 2)
        
        # IAM-20 should not be in mapping as none of its controls have findings
        self.assertNotIn('IAM-20', mapping)
        
    @patch('sip_security_hub_mapping.s3_client.boto3.client')
    def test_map_questions_to_findings_empty_inputs(self, mock_boto3_client):
        mock_boto3_client.return_value = MagicMock()
        s3_client = S3Client()
        mapping_service = MappingService(s3_client)
        
        # Test with empty inputs
        mapping = mapping_service.map_sip_to_findings({}, [])
        self.assertEqual(mapping, {})

    @patch('sip_security_hub_mapping.s3_client.boto3.client')
    @patch('sip_security_hub_mapping.security_hub_client.boto3.client')
    def test_lambda_handler(self, mock_securityhub_client, mock_s3_client):
        # Setup mocks
        mock_securityhub = MagicMock()
        mock_s3 = MagicMock()
        
        mock_securityhub_client.return_value = mock_securityhub
        mock_s3_client.return_value = mock_s3
        
        # Mock S3 response for SIP mapping
        mock_response = {
            'Body': MagicMock()
        }
        mock_response['Body'].read.return_value = json.dumps(self.mock_sip_mapping).encode('utf-8')
        mock_s3.get_object.return_value = mock_response
        
        mock_paginator = MagicMock()
        mock_paginator.paginate.return_value = [{'Findings': [self.mock_finding]}]
        mock_securityhub.get_paginator.return_value = mock_paginator
        
        # Set environment variables
        with patch.dict('os.environ', {
            'S3_BUCKET_NAME': 'test-bucket',
            'MAPPING_BUCKET': 'test-mapping-bucket',
            'MAPPING_FILE': 'sip-sechub-mapping.json'
        }):
            response = lambda_handler({}, {})
        
        self.assertEqual(response['statusCode'], 200)
        response_body = json.loads(response['body'])
        self.assertEqual(response_body['bucket'], 'test-bucket')
        self.assertTrue('security-hub-report-' in response_body['findings_report'])
        self.assertTrue('security-hub-sip-mapping-' in response_body['mapping_report'])

        # Verify S3 put_object was called twice
        self.assertEqual(mock_s3.put_object.call_count, 2)

if __name__ == '__main__':
    unittest.main()