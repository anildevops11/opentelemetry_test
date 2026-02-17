"""File processing logic for AWS Lambda S3 pipeline.

This module provides the core file transformation logic with format validation
and metadata preservation.
"""

from typing import Dict


class UnsupportedFormatError(Exception):
    """Raised when a file format is not supported for processing."""
    pass


class ProcessingError(Exception):
    """Raised when file transformation fails."""
    pass


class FileProcessor:
    """Processes and transforms file content.
    
    Provides simple text transformation with format validation and
    metadata preservation.
    """
    
    def __init__(self):
        """Initialize the file processor."""
        self.last_metadata: Dict[str, str] = {}
    
    def process(self, content: bytes, metadata: Dict[str, str]) -> bytes:
        """Transform file content.
        
        Applies a simple transformation to text files: converts to uppercase
        and adds a prefix. Validates file format based on content-type metadata.
        
        Args:
            content: Raw file bytes to process
            metadata: File metadata including content-type
            
        Returns:
            Transformed file bytes
            
        Raises:
            UnsupportedFormatError: If file format is not supported
            ProcessingError: If transformation fails
        """
        # Preserve metadata
        self.last_metadata = metadata.copy()
        
        # Validate file format
        content_type = metadata.get('content-type', metadata.get('ContentType', ''))
        
        # Support text files only
        if not self._is_text_format(content_type):
            raise UnsupportedFormatError(
                f"Unsupported file format: {content_type}. Only text formats are supported."
            )
        
        try:
            # Decode bytes to string
            text = content.decode('utf-8')
            
            # Apply transformation: add prefix and uppercase
            transformed = f"PROCESSED: {text.upper()}"
            
            # Encode back to bytes
            return transformed.encode('utf-8')
            
        except UnicodeDecodeError as e:
            raise ProcessingError(f"Failed to decode file content as UTF-8: {e}")
        except Exception as e:
            raise ProcessingError(f"Failed to process file: {e}")
    
    def _is_text_format(self, content_type: str) -> bool:
        """Check if content type is a supported text format.
        
        Args:
            content_type: MIME type or content type string
            
        Returns:
            True if format is supported, False otherwise
        """
        if not content_type:
            # If no content type specified, assume text/plain
            return True
        
        # Supported text formats
        text_formats = [
            'text/',
            'application/json',
            'application/xml',
            'application/javascript',
        ]
        
        content_type_lower = content_type.lower()
        return any(fmt in content_type_lower for fmt in text_formats)
