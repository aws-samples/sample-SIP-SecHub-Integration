"""Tests for SecurityHubClient."""

import unittest
from unittest.mock import patch, MagicMock

from sip_security_hub_mapping import SecurityHubClient


class TestSecurityHubClient(unittest.TestCase):
    """Test cases for SecurityHubClient."""
    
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
            'Compliance': {
                'SecurityControlId': 'IAM.1',
                'Status': 'FAILED'
            }
        }
    
    @patch('sip_security_hub_mapping.security_hub_client.boto3.client')
    def test_get_findings(self, mock_boto3_client):
        """Test retrieving findings from Security Hub."""
        mock_client = MagicMock()
        mock_paginator = MagicMock()
        mock_paginator.paginate.return_value = [{'Findings': [self.mock_finding]}]
        mock_client.get_paginator.return_value = mock_paginator
        mock_boto3_client.return_value = mock_client
        
        client = SecurityHubClient()
        findings = client.get_findings()
        
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]['Id'], 'test-finding-1')
    
    @patch('sip_security_hub_mapping.security_hub_client.boto3.client')
    def test_format_findings(self, mock_boto3_client):
        """Test formatting findings into structured reports."""
        mock_boto3_client.return_value = MagicMock()
        client = SecurityHubClient()
        
        formatted = client.format_findings([self.mock_finding])
        
        self.assertEqual(len(formatted), 1)
        self.assertEqual(formatted[0].security_control_id, 'IAM.1')
        self.assertEqual(len(formatted[0].findings), 1)
        self.assertEqual(formatted[0].findings[0].finding_id, 'test-finding-1')
        self.assertEqual(formatted[0].statistics.total_findings, 1)
        self.assertEqual(formatted[0].statistics.failed_findings, 1)


if __name__ == '__main__':
    unittest.main()