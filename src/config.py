"""Configuration management for AWS Lambda S3 processing pipeline.

This module provides environment-based configuration with validation.
"""

import os
from typing import Optional


class ConfigError(Exception):
    """Raised when required configuration is missing or invalid."""
    pass


class Config:
    """Configuration class that reads from environment variables.
    
    Provides type-safe access to configuration values and validates
    required configuration on startup.
    """
    
    def __init__(self):
        """Initialize configuration from environment variables."""
        self._input_bucket = os.environ.get('INPUT_BUCKET')
        self._output_bucket = os.environ.get('OUTPUT_BUCKET')
        self._otel_endpoint = os.environ.get('OTEL_ENDPOINT')
        self._service_name = os.environ.get('SERVICE_NAME', 's3-file-processor')
        self._log_level = os.environ.get('LOG_LEVEL', 'INFO')
    
    @property
    def input_bucket(self) -> str:
        """S3 input bucket name."""
        return self._input_bucket
    
    @property
    def output_bucket(self) -> str:
        """S3 output bucket name."""
        return self._output_bucket
    
    @property
    def otel_endpoint(self) -> str:
        """OpenTelemetry collector endpoint."""
        return self._otel_endpoint
    
    @property
    def service_name(self) -> str:
        """Service name for telemetry."""
        return self._service_name
    
    @property
    def log_level(self) -> str:
        """Logging level."""
        return self._log_level
    
    def validate(self) -> None:
        """Validate required configuration.
        
        Raises:
            ConfigError: If required configuration is missing.
        """
        missing = []
        
        if not self._input_bucket:
            missing.append('INPUT_BUCKET')
        
        if not self._output_bucket:
            missing.append('OUTPUT_BUCKET')
        
        if not self._otel_endpoint:
            missing.append('OTEL_ENDPOINT')
        
        if missing:
            raise ConfigError(
                f"Missing required environment variables: {', '.join(missing)}"
            )
