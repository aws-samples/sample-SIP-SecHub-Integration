"""Security Hub client for retrieving findings."""

import logging
from typing import List, Dict, Any

import boto3
from botocore.exceptions import ClientError

from .models import FormattedFinding, SecurityControlReport, FindingStatistics

logger = logging.getLogger(__name__)


class SecurityHubClient:
    """Client for interacting with AWS Security Hub."""
    
    def __init__(self):
        self.client = boto3.client(
            "securityhub",
            config=boto3.session.Config(
                retries={'max_attempts': 3, 'mode': 'adaptive'}
            )
        )
    
    def get_findings(self) -> List[Dict[str, Any]]:
        """Retrieve active findings from Security Hub."""
        findings = []
        paginator = self.client.get_paginator("get_findings")
        
        try:
            for page in paginator.paginate(
                Filters={"RecordState": [{"Value": "ACTIVE", "Comparison": "EQUALS"}]}
            ):
                findings.extend(page["Findings"])
            logger.info(f"Retrieved {len(findings)} findings from Security Hub")
            return findings
        except ClientError as e:
            logger.error(f"Error retrieving findings: {e}")
            raise
    
    def format_findings(self, findings: List[Dict[str, Any]]) -> List[SecurityControlReport]:
        """Format findings into structured reports grouped by SecurityControlId."""
        findings_by_control = {}
        
        for finding in findings:
            security_control_id = finding.get("Compliance", {}).get("SecurityControlId")
            if not security_control_id:
                continue
            
            formatted_finding = self._format_single_finding(finding)
            
            if security_control_id not in findings_by_control:
                findings_by_control[security_control_id] = {
                    "findings": [],
                    "total": 0,
                    "failed": 0,
                    "title": formatted_finding.title,
                }
            
            findings_by_control[security_control_id]["findings"].append(formatted_finding)
            findings_by_control[security_control_id]["total"] += 1
            findings_by_control[security_control_id]["title"] = formatted_finding.title
            
            status = finding.get("Compliance", {}).get("Status", "").upper()
            if status in ["FAILED", "FAILED_WITH_ERRORS"]:
                findings_by_control[security_control_id]["failed"] += 1
        
        return [
            SecurityControlReport(
                security_control_id=control_id,
                findings=data["findings"],
                statistics=FindingStatistics(
                    title=data["title"],
                    total_findings=data["total"],
                    failed_findings=data["failed"],
                    summary=f"{data['failed']} out of {data['total']} failed",
                ),
            )
            for control_id, data in findings_by_control.items()
        ]
    
    def _format_single_finding(self, finding: Dict[str, Any]) -> FormattedFinding:
        """Format a single finding into structured data."""
        resources = finding.get("Resources", [{}])
        resource = resources[0] if resources else {}
        
        return FormattedFinding(
            finding_id=finding.get("Id", ""),
            title=finding.get("Title", ""),
            description=finding.get("Description", ""),
            severity=finding.get("Severity", {}).get("Label"),
            status=finding.get("Compliance", {}).get("Status"),
            resource_type=resource.get("Type"),
            resource_id=resource.get("Id"),
            created_at=finding.get("CreatedAt"),
            updated_at=finding.get("UpdatedAt"),
        )