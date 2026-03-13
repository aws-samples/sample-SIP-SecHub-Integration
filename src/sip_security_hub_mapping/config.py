"""Configuration management for SIP-SecurityHub-Mapping."""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """Application configuration."""
    
    s3_bucket_name: str
    s3_folder_name: str
    mapping_bucket: str
    mapping_file: str
    
    @classmethod
    def from_env(cls) -> "Config":
        """Create configuration from environment variables."""
        return cls(
            s3_bucket_name=os.environ["S3_BUCKET_NAME"],
            s3_folder_name=os.environ.get("S3_FOLDER_NAME", "security-hub-reports"),
            mapping_bucket=os.environ["MAPPING_BUCKET"],
            mapping_file=os.environ["MAPPING_FILE"],
        )