"""Unit tests for FileProcessor class."""

import pytest
from src.file_processor import FileProcessor, UnsupportedFormatError, ProcessingError


def test_process_text_file_with_transformation():
    """Test that FileProcessor transforms text content correctly."""
    processor = FileProcessor()
    content = b"hello world"
    metadata = {"content-type": "text/plain"}
    
    result = processor.process(content, metadata)
    
    assert result == b"PROCESSED: HELLO WORLD"


def test_process_preserves_metadata():
    """Test that FileProcessor preserves metadata."""
    processor = FileProcessor()
    content = b"test"
    metadata = {"content-type": "text/plain", "custom-key": "custom-value"}
    
    processor.process(content, metadata)
    
    assert processor.last_metadata == metadata
    assert processor.last_metadata["custom-key"] == "custom-value"


def test_process_unsupported_format_raises_error():
    """Test that unsupported formats raise UnsupportedFormatError."""
    processor = FileProcessor()
    content = b"\x89PNG\r\n\x1a\n"  # PNG header
    metadata = {"content-type": "image/png"}
    
    with pytest.raises(UnsupportedFormatError) as exc_info:
        processor.process(content, metadata)
    
    assert "image/png" in str(exc_info.value)
    assert "Unsupported file format" in str(exc_info.value)


def test_process_json_format():
    """Test that JSON format is supported."""
    processor = FileProcessor()
    content = b'{"key": "value"}'
    metadata = {"content-type": "application/json"}
    
    result = processor.process(content, metadata)
    
    assert result == b'PROCESSED: {"KEY": "VALUE"}'


def test_process_empty_content():
    """Test processing empty file content."""
    processor = FileProcessor()
    content = b""
    metadata = {"content-type": "text/plain"}
    
    result = processor.process(content, metadata)
    
    assert result == b"PROCESSED: "


def test_process_no_content_type_assumes_text():
    """Test that missing content-type is treated as text."""
    processor = FileProcessor()
    content = b"test content"
    metadata = {}
    
    result = processor.process(content, metadata)
    
    assert result == b"PROCESSED: TEST CONTENT"


def test_process_invalid_utf8_raises_processing_error():
    """Test that invalid UTF-8 content raises ProcessingError."""
    processor = FileProcessor()
    content = b"\xff\xfe"  # Invalid UTF-8
    metadata = {"content-type": "text/plain"}
    
    with pytest.raises(ProcessingError) as exc_info:
        processor.process(content, metadata)
    
    assert "Failed to decode" in str(exc_info.value)
