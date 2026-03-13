"""AWS Lambda function for generating Security Hub reports."""

import json
import logging
from typing import Dict, Any

from sip_security_hub_mapping import Config, ReportGenerator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Main Lambda handler function."""
    try:
        # Load configuration
        config = Config.from_env()
        
        # Generate reports
        report_generator = ReportGenerator(config)
        report_keys = report_generator.generate_reports()
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Security Hub reports generated successfully",
                "bucket": config.s3_bucket_name,
                "findings_report": report_keys["findings_report"],
                "mapping_report": report_keys["mapping_report"],
            })
        }
        
    except Exception as e:
        logger.exception("Error generating Security Hub reports")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "message": f"Error generating Security Hub reports: {str(e)}"
            })
        }
