"""Report generation service."""

import logging
from datetime import datetime, timezone
from typing import Dict, List, Any

from .config import Config
from .models import SecurityControlReport, SipMappingEntry
from .s3_client import S3Client
from .security_hub_client import SecurityHubClient
from .mapping_service import MappingService

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Service for generating SecurityHub reports."""
    
    def __init__(self, config: Config):
        self.config = config
        self.s3_client = S3Client()
        self.security_hub_client = SecurityHubClient()
        self.mapping_service = MappingService(self.s3_client)
    
    def generate_reports(self) -> Dict[str, str]:
        """Generate both SecurityHub findings and SIP mapping reports."""
        try:
            # Get and format findings
            findings = self.security_hub_client.get_findings()
            security_reports = self.security_hub_client.format_findings(findings)
            
            # Load SIP mapping
            sip_mapping = self.mapping_service.load_sip_mapping(
                self.config.mapping_bucket, 
                self.config.mapping_file
            )
            
            # Generate SIP mapping report
            sip_mapping_report = self.mapping_service.map_sip_to_findings(
                sip_mapping, 
                security_reports
            )
            
            # Generate timestamp for filenames
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H-%M-%S")
            
            # Upload findings report
            findings_key = f"{self.config.s3_folder_name}/security-hub-report-{timestamp}.json"
            findings_data = self._serialize_security_reports(security_reports)
            self.s3_client.put_json_object(
                self.config.s3_bucket_name, 
                findings_key, 
                findings_data
            )
            
            # Upload SIP mapping report
            mapping_key = f"{self.config.s3_folder_name}/security-hub-sip-mapping-{timestamp}.json"
            mapping_data = self._serialize_sip_mapping(sip_mapping_report)
            self.s3_client.put_json_object(
                self.config.s3_bucket_name, 
                mapping_key, 
                mapping_data
            )
            
            logger.info("Successfully generated and uploaded both reports")
            
            return {
                "findings_report": findings_key,
                "mapping_report": mapping_key,
            }
        except Exception as e:
            logger.exception("Failed to generate reports")
            raise
    
    def _serialize_security_reports(self, reports: List[SecurityControlReport]) -> List[Dict[str, Any]]:
        """Serialize security reports to JSON-compatible format."""
        return [
            {
                "SecurityControlId": report.security_control_id,
                "Findings": [
                    {
                        "Finding_id": finding.finding_id,
                        "Title": finding.title,
                        "Description": finding.description,
                        "Severity": finding.severity,
                        "Status": finding.status,
                        "ResourceType": finding.resource_type,
                        "ResourceId": finding.resource_id,
                        "CreatedAt": finding.created_at,
                        "UpdatedAt": finding.updated_at,
                    }
                    for finding in report.findings
                ],
                "Statistics": {
                    "Title": report.statistics.title,
                    "TotalFindings": report.statistics.total_findings,
                    "FailedFindings": report.statistics.failed_findings,
                    "Summary": report.statistics.summary,
                },
            }
            for report in reports
        ]
    
    def _serialize_sip_mapping(self, mapping: Dict[str, List[SipMappingEntry]]) -> Dict[str, Any]:
        """Serialize SIP mapping to JSON-compatible format."""
        return {
            sip_id: [
                {
                    "secHub_id": entry.sec_hub_id,
                    "statistics": {
                        "Title": entry.statistics.title,
                        "TotalFindings": entry.statistics.total_findings,
                        "FailedFindings": entry.statistics.failed_findings,
                        "Summary": entry.statistics.summary,
                    },
                }
                for entry in entries
            ]
            for sip_id, entries in mapping.items()
        }