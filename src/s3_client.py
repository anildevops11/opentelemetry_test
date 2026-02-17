"""S3 client wrapper with OpenTelemetry instrumentation and retry logic.

This module provides a wrapper around boto3 S3 operations with automatic
span creation, retry logic with exponential backoff, and proper error handling.
"""

import time
import random
from typing import Dict, Tuple, Optional
import boto3
from botocore.exceptions import ClientError

from otel_instrumentation import OTelInstrumentation


class S3Error(Exception):
    """Base exception for S3 operations."""
    pass


class S3Client:
    """S3 client with instrumentation and retry logic.
    
    Wraps boto3 S3 operations with OpenTelemetry spans, exponential backoff
    retry logic for transient errors, and proper error classification.
    """
    
    # Retry configuration
    MAX_RETRIES = 3
    BASE_DELAY = 1.0  # seconds
    MAX_DELAY = 10.0  # seconds
    EXPONENTIAL_BASE = 2
    
    # Retryable error codes
    RETRYABLE_ERROR_CODES = {
        'RequestTimeout',
        'RequestTimeoutException',
        'PriorRequestNotComplete',
        'ConnectionError',
        'HTTPClientError',
        'Throttling',
        'ThrottlingException',
        'ThrottledException',
        'RequestThrottledException',
        'TooManyRequestsException',
        'ProvisionedThroughputExceededException',
        'SlowDown',
        'RequestLimitExceeded',
        'BandwidthLimitExceeded',
        'ServiceUnavailable',
        'ServiceUnavailableException',
        'InternalError',
        'InternalServerError',
    }
    
    def __init__(self, otel: Optional[OTelInstrumentation] = None, 
                 endpoint_url: Optional[str] = None):
        """Initialize S3 client.
        
        Args:
            otel: OpenTelemetry instrumentation instance for span creation
            endpoint_url: Optional S3 endpoint URL (for LocalStack testing)
        """
        self._otel = otel
        self._s3_client = boto3.client('s3', endpoint_url=endpoint_url)
    
    def get_object(self, bucket: str, key: str) -> Tuple[bytes, Dict[str, str]]:
        """Retrieve object from S3 with retry logic.
        
        Creates a span for the operation and retries on transient errors
        with exponential backoff.
        
        Args:
            bucket: S3 bucket name
            key: Object key
            
        Returns:
            Tuple of (content bytes, metadata dict)
            
        Raises:
            S3Error: On S3 operation failures
        """
        operation_name = "s3.get_object"
        attributes = {
            "s3.bucket": bucket,
            "s3.key": key,
            "s3.operation": "GetObject"
        }
        
        if self._otel:
            with self._otel.create_span(operation_name, attributes) as span:
                return self._get_object_with_retry(bucket, key, span)
        else:
            return self._get_object_with_retry(bucket, key, None)
    
    def _get_object_with_retry(self, bucket: str, key: str, span) -> Tuple[bytes, Dict[str, str]]:
        """Internal method to get object with retry logic.
        
        Args:
            bucket: S3 bucket name
            key: Object key
            span: Optional span for recording retry attempts
            
        Returns:
            Tuple of (content bytes, metadata dict)
            
        Raises:
            S3Error: On S3 operation failures
        """
        last_error = None
        
        for attempt in range(self.MAX_RETRIES):
            try:
                response = self._s3_client.get_object(Bucket=bucket, Key=key)
                
                # Read content
                content = response['Body'].read()
                
                # Extract metadata
                metadata = {
                    'ContentType': response.get('ContentType', ''),
                    'ContentLength': str(response.get('ContentLength', 0)),
                    'LastModified': str(response.get('LastModified', '')),
                    'ETag': response.get('ETag', ''),
                }
                
                # Add custom metadata if present
                if 'Metadata' in response:
                    metadata.update(response['Metadata'])
                
                # Record success
                if span:
                    span.set_attribute("s3.attempts", attempt + 1)
                    span.set_attribute("s3.content_length", len(content))
                
                return content, metadata
                
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', '')
                error_message = e.response.get('Error', {}).get('Message', str(e))
                last_error = e
                
                # Check if error is retryable
                if self._is_retryable_error(error_code):
                    if attempt < self.MAX_RETRIES - 1:
                        # Calculate delay with exponential backoff and jitter
                        delay = self._calculate_backoff_delay(attempt)
                        
                        if span:
                            span.add_event(
                                f"Retry attempt {attempt + 1} after {delay:.2f}s",
                                {"error.code": error_code, "error.message": error_message}
                            )
                        
                        time.sleep(delay)
                        continue
                
                # Non-retryable error or max retries exceeded
                if span:
                    span.set_attribute("s3.error_code", error_code)
                    span.set_attribute("s3.attempts", attempt + 1)
                
                raise S3Error(
                    f"Failed to get object s3://{bucket}/{key}: "
                    f"[{error_code}] {error_message}"
                ) from e
            
            except Exception as e:
                # Unexpected error
                if span:
                    span.set_attribute("s3.attempts", attempt + 1)
                
                raise S3Error(
                    f"Unexpected error getting object s3://{bucket}/{key}: {e}"
                ) from e
        
        # Should not reach here, but handle max retries exceeded
        raise S3Error(
            f"Max retries ({self.MAX_RETRIES}) exceeded for s3://{bucket}/{key}"
        ) from last_error
    
    def put_object(self, bucket: str, key: str, content: bytes, 
                   metadata: Optional[Dict[str, str]] = None) -> None:
        """Write object to S3 with retry logic.
        
        Creates a span for the operation and retries on transient errors
        with exponential backoff.
        
        Args:
            bucket: S3 bucket name
            key: Object key
            content: Object content bytes
            metadata: Optional object metadata
            
        Raises:
            S3Error: On S3 operation failures
        """
        operation_name = "s3.put_object"
        attributes = {
            "s3.bucket": bucket,
            "s3.key": key,
            "s3.operation": "PutObject",
            "s3.content_length": len(content)
        }
        
        if self._otel:
            with self._otel.create_span(operation_name, attributes) as span:
                self._put_object_with_retry(bucket, key, content, metadata, span)
        else:
            self._put_object_with_retry(bucket, key, content, metadata, None)
    
    def _put_object_with_retry(self, bucket: str, key: str, content: bytes,
                               metadata: Optional[Dict[str, str]], span) -> None:
        """Internal method to put object with retry logic.
        
        Args:
            bucket: S3 bucket name
            key: Object key
            content: Object content bytes
            metadata: Optional object metadata
            span: Optional span for recording retry attempts
            
        Raises:
            S3Error: On S3 operation failures
        """
        last_error = None
        
        # Prepare put_object parameters
        put_params = {
            'Bucket': bucket,
            'Key': key,
            'Body': content,
        }
        
        # Add metadata if provided
        if metadata:
            # Separate standard metadata from custom metadata
            custom_metadata = {}
            
            if 'ContentType' in metadata or 'content-type' in metadata:
                put_params['ContentType'] = metadata.get('ContentType', metadata.get('content-type', ''))
            
            # Add custom metadata (must not include standard S3 fields)
            for k, v in metadata.items():
                if k not in ['ContentType', 'content-type', 'ContentLength', 'LastModified', 'ETag']:
                    custom_metadata[k] = v
            
            if custom_metadata:
                put_params['Metadata'] = custom_metadata
        
        for attempt in range(self.MAX_RETRIES):
            try:
                self._s3_client.put_object(**put_params)
                
                # Record success
                if span:
                    span.set_attribute("s3.attempts", attempt + 1)
                
                return
                
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', '')
                error_message = e.response.get('Error', {}).get('Message', str(e))
                last_error = e
                
                # Check if error is retryable
                if self._is_retryable_error(error_code):
                    if attempt < self.MAX_RETRIES - 1:
                        # Calculate delay with exponential backoff and jitter
                        delay = self._calculate_backoff_delay(attempt)
                        
                        if span:
                            span.add_event(
                                f"Retry attempt {attempt + 1} after {delay:.2f}s",
                                {"error.code": error_code, "error.message": error_message}
                            )
                        
                        time.sleep(delay)
                        continue
                
                # Non-retryable error or max retries exceeded
                if span:
                    span.set_attribute("s3.error_code", error_code)
                    span.set_attribute("s3.attempts", attempt + 1)
                
                raise S3Error(
                    f"Failed to put object s3://{bucket}/{key}: "
                    f"[{error_code}] {error_message}"
                ) from e
            
            except Exception as e:
                # Unexpected error
                if span:
                    span.set_attribute("s3.attempts", attempt + 1)
                
                raise S3Error(
                    f"Unexpected error putting object s3://{bucket}/{key}: {e}"
                ) from e
        
        # Should not reach here, but handle max retries exceeded
        raise S3Error(
            f"Max retries ({self.MAX_RETRIES}) exceeded for s3://{bucket}/{key}"
        ) from last_error
    
    def _is_retryable_error(self, error_code: str) -> bool:
        """Check if an S3 error code is retryable.
        
        Args:
            error_code: AWS error code from ClientError
            
        Returns:
            True if error is retryable, False otherwise
        """
        return error_code in self.RETRYABLE_ERROR_CODES
    
    def _calculate_backoff_delay(self, attempt: int) -> float:
        """Calculate exponential backoff delay with jitter.
        
        Uses exponential backoff: delay = base * (exponential_base ^ attempt)
        Adds random jitter to prevent thundering herd.
        Caps delay at MAX_DELAY.
        
        Args:
            attempt: Current attempt number (0-indexed)
            
        Returns:
            Delay in seconds
        """
        # Calculate exponential delay
        delay = self.BASE_DELAY * (self.EXPONENTIAL_BASE ** attempt)
        
        # Cap at max delay
        delay = min(delay, self.MAX_DELAY)
        
        # Add jitter (±25% of delay)
        jitter = delay * 0.25 * (2 * random.random() - 1)
        delay += jitter
        
        # Ensure non-negative
        return max(0, delay)
