"""Data models for SIP-SecurityHub-Mapping."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any


@dataclass
class FindingStatistics:
    """Statistics for a security control."""
    
    title: str
    total_findings: int
    failed_findings: int
    summary: str


@dataclass
class FormattedFinding:
    """Formatted security hub finding."""
    
    finding_id: str
    title: str
    description: str
    severity: Optional[str]
    status: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]


@dataclass
class SecurityControlReport:
    """Report for a security control with findings and statistics."""
    
    security_control_id: str
    findings: List[FormattedFinding]
    statistics: FindingStatistics


@dataclass
class SipMappingEntry:
    """Entry mapping SIP ID to SecurityHub control statistics."""
    
    sec_hub_id: str
    statistics: FindingStatistics