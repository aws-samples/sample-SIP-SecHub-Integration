"""Service for mapping SIP questions to SecurityHub findings."""

import logging
from typing import Dict, List

from .models import SecurityControlReport, SipMappingEntry
from .s3_client import S3Client

logger = logging.getLogger(__name__)


class MappingService:
    """Service for handling SIP to SecurityHub mapping operations."""
    
    def __init__(self, s3_client: S3Client):
        self.s3_client = s3_client
    
    def load_sip_mapping(self, bucket: str, key: str) -> Dict[str, List[str]]:
        """Load SIP to SecurityHub mapping from S3."""
        try:
            return self.s3_client.get_json_object(bucket, key)
        except Exception as e:
            logger.error("Failed to load SIP mapping", extra={"bucket": bucket, "key": key})
            raise
    
    def map_sip_to_findings(
        self, 
        sip_mapping: Dict[str, List[str]], 
        security_reports: List[SecurityControlReport]
    ) -> Dict[str, List[SipMappingEntry]]:
        """Map SIP IDs to their corresponding SecurityHub findings and statistics."""
        # Create lookup for security control statistics
        control_stats = {
            report.security_control_id: report.statistics 
            for report in security_reports
        }
        
        sip_findings_mapping = {}
        
        for sip_id, sec_hub_ids in sip_mapping.items():
            # Filter out empty strings
            valid_sec_hub_ids = [id for id in sec_hub_ids if id]
            
            # Find statistics for each SecurityHub ID
            entries = []
            for sec_hub_id in valid_sec_hub_ids:
                if sec_hub_id in control_stats:
                    entries.append(SipMappingEntry(
                        sec_hub_id=sec_hub_id,
                        statistics=control_stats[sec_hub_id]
                    ))
            
            if entries:  # Only add if we found statistics
                sip_findings_mapping[sip_id] = entries
        
        logger.info(f"Mapped {len(sip_findings_mapping)} SIP IDs to SecurityHub findings")
        return sip_findings_mapping