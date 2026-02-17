"""Unit tests for S3Client class."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from botocore.exceptions import ClientError

from src.s3_client import S3Client, S3Error
from src.otel_instrumentation import OTelInstrumentation


@pytest.fixture
def mock_otel():
    """Create a mock OTelInstrumentation instance."""
    otel = Mock(spec=OTelInstrumentation)
    # Mock create_span to return a context manager
    mock_span = MagicMock()
    otel.create_span.return_value.__enter__ = Mock(return_value=mock_span)
    otel.create_span.return_value.__exit__ = Mock(return_value=False)
    return otel


@pytest.fixture
def mock_boto3_client():
    """Create a mock boto3 S3 client."""
    with patch('src.s3_client.boto3.client') as mock_client:
        yield mock_client.return_value


def test_get_object_success(mock_otel, mock_boto3_client):
    """Test successful get_object with mocked boto3."""
    # Setup mock response
    mock_response = {
        'Body': Mock(read=Mock(return_value=b'test content')),
        'ContentType': 'text/plain',
        'ContentLength': 12,
        'LastModified': '2024-01-01',
        'ETag': '"abc123"',
        'Metadata': {'custom-key': 'custom-value'}
    }
    mock_boto3_client.get_object.return_value = mock_response
    
    # Create client and call get_object
    client = S3Client(otel=mock_otel)
    content, metadata = client.get_object('test-bucket', 'test-key')
    
    # Verify results
    assert content == b'test content'
    assert metadata['ContentType'] == 'text/plain'
    assert metadata['custom-key'] == 'custom-value'
    
    # Verify boto3 was called correctly
    mock_boto3_client.get_object.assert_called_once_with(
        Bucket='test-bucket',
        Key='test-key'
    )
    
    # Verify span was created
    mock_otel.create_span.assert_called_once()
    call_args = mock_otel.create_span.call_args
    assert call_args[0][0] == 's3.get_object'
    assert call_args[0][1]['s3.bucket'] == 'test-bucket'
    assert call_args[0][1]['s3.key'] == 'test-key'


def test_get_object_without_otel(mock_boto3_client):
    """Test get_object works without OTel instrumentation."""
    mock_response = {
        'Body': Mock(read=Mock(return_value=b'test content')),
        'ContentType': 'text/plain',
        'ContentLength': 12,
        'LastModified': '2024-01-01',
        'ETag': '"abc123"',
    }
    mock_boto3_client.get_object.return_value = mock_response
    
    client = S3Client(otel=None)
    content, metadata = client.get_object('test-bucket', 'test-key')
    
    assert content == b'test content'
    assert metadata['ContentType'] == 'text/plain'


def test_put_object_success(mock_otel, mock_boto3_client):
    """Test successful put_object with mocked boto3."""
    mock_boto3_client.put_object.return_value = {}
    
    client = S3Client(otel=mock_otel)
    metadata = {'ContentType': 'text/plain', 'custom-key': 'custom-value'}
    
    client.put_object('test-bucket', 'test-key', b'test content', metadata)
    
    # Verify boto3 was called correctly
    mock_boto3_client.put_object.assert_called_once()
    call_args = mock_boto3_client.put_object.call_args
    assert call_args[1]['Bucket'] == 'test-bucket'
    assert call_args[1]['Key'] == 'test-key'
    assert call_args[1]['Body'] == b'test content'
    assert call_args[1]['ContentType'] == 'text/plain'
    assert call_args[1]['Metadata'] == {'custom-key': 'custom-value'}
    
    # Verify span was created
    mock_otel.create_span.assert_called_once()
    call_args = mock_otel.create_span.call_args
    assert call_args[0][0] == 's3.put_object'
    assert call_args[0][1]['s3.bucket'] == 'test-bucket'


def test_put_object_without_metadata(mock_otel, mock_boto3_client):
    """Test put_object without metadata."""
    mock_boto3_client.put_object.return_value = {}
    
    client = S3Client(otel=mock_otel)
    client.put_object('test-bucket', 'test-key', b'test content')
    
    # Verify boto3 was called without metadata
    call_args = mock_boto3_client.put_object.call_args
    assert 'Metadata' not in call_args[1]


def test_get_object_retry_on_throttling(mock_otel, mock_boto3_client):
    """Test retry on throttling error (429)."""
    # First call raises throttling error, second succeeds
    throttle_error = ClientError(
        {'Error': {'Code': 'Throttling', 'Message': 'Rate exceeded'}},
        'GetObject'
    )
    
    mock_response = {
        'Body': Mock(read=Mock(return_value=b'test content')),
        'ContentType': 'text/plain',
        'ContentLength': 12,
        'LastModified': '2024-01-01',
        'ETag': '"abc123"',
    }
    
    mock_boto3_client.get_object.side_effect = [throttle_error, mock_response]
    
    client = S3Client(otel=mock_otel)
    
    # Should succeed after retry
    with patch('src.s3_client.time.sleep'):  # Mock sleep to speed up test
        content, metadata = client.get_object('test-bucket', 'test-key')
    
    assert content == b'test content'
    assert mock_boto3_client.get_object.call_count == 2


def test_get_object_no_retry_on_access_denied(mock_otel, mock_boto3_client):
    """Test no retry on access denied (403)."""
    access_denied_error = ClientError(
        {'Error': {'Code': 'AccessDenied', 'Message': 'Access Denied'}},
        'GetObject'
    )
    
    mock_boto3_client.get_object.side_effect = access_denied_error
    
    client = S3Client(otel=mock_otel)
    
    # Should fail immediately without retry
    with pytest.raises(S3Error) as exc_info:
        client.get_object('test-bucket', 'test-key')
    
    assert 'AccessDenied' in str(exc_info.value)
    assert mock_boto3_client.get_object.call_count == 1


def test_get_object_missing_file(mock_otel, mock_boto3_client):
    """Test edge case: missing file (404)."""
    not_found_error = ClientError(
        {'Error': {'Code': 'NoSuchKey', 'Message': 'The specified key does not exist'}},
        'GetObject'
    )
    
    mock_boto3_client.get_object.side_effect = not_found_error
    
    client = S3Client(otel=mock_otel)
    
    with pytest.raises(S3Error) as exc_info:
        client.get_object('test-bucket', 'missing-key')
    
    assert 'NoSuchKey' in str(exc_info.value)
    assert mock_boto3_client.get_object.call_count == 1


def test_put_object_retry_on_timeout(mock_otel, mock_boto3_client):
    """Test retry on timeout error."""
    timeout_error = ClientError(
        {'Error': {'Code': 'RequestTimeout', 'Message': 'Request timeout'}},
        'PutObject'
    )
    
    mock_boto3_client.put_object.side_effect = [timeout_error, {}]
    
    client = S3Client(otel=mock_otel)
    
    # Should succeed after retry
    with patch('src.s3_client.time.sleep'):
        client.put_object('test-bucket', 'test-key', b'test content')
    
    assert mock_boto3_client.put_object.call_count == 2


def test_get_object_max_retries_exceeded(mock_otel, mock_boto3_client):
    """Test that max retries are respected."""
    throttle_error = ClientError(
        {'Error': {'Code': 'Throttling', 'Message': 'Rate exceeded'}},
        'GetObject'
    )
    
    # Always fail with throttling
    mock_boto3_client.get_object.side_effect = throttle_error
    
    client = S3Client(otel=mock_otel)
    
    with patch('src.s3_client.time.sleep'):
        with pytest.raises(S3Error) as exc_info:
            client.get_object('test-bucket', 'test-key')
    
    # Should have tried MAX_RETRIES times
    assert mock_boto3_client.get_object.call_count == S3Client.MAX_RETRIES
    assert 'Throttling' in str(exc_info.value)


def test_is_retryable_error():
    """Test retryable error classification."""
    client = S3Client()
    
    # Retryable errors
    assert client._is_retryable_error('Throttling') is True
    assert client._is_retryable_error('RequestTimeout') is True
    assert client._is_retryable_error('ServiceUnavailable') is True
    assert client._is_retryable_error('InternalError') is True
    
    # Non-retryable errors
    assert client._is_retryable_error('AccessDenied') is False
    assert client._is_retryable_error('NoSuchKey') is False
    assert client._is_retryable_error('InvalidBucketName') is False


def test_calculate_backoff_delay():
    """Test exponential backoff calculation."""
    client = S3Client()
    
    # Test that delay increases exponentially
    delay_0 = client._calculate_backoff_delay(0)
    delay_1 = client._calculate_backoff_delay(1)
    delay_2 = client._calculate_backoff_delay(2)
    
    # Delays should generally increase (accounting for jitter)
    assert delay_0 >= 0
    assert delay_1 > delay_0 * 0.5  # Allow for jitter
    assert delay_2 > delay_1 * 0.5
    
    # Test max delay cap
    delay_large = client._calculate_backoff_delay(10)
    assert delay_large <= S3Client.MAX_DELAY * 1.25  # Allow for jitter


def test_get_object_with_endpoint_url():
    """Test S3Client initialization with custom endpoint URL."""
    with patch('src.s3_client.boto3.client') as mock_boto3:
        client = S3Client(endpoint_url='http://localhost:4566')
        
        # Verify boto3 client was created with endpoint_url
        mock_boto3.assert_called_once_with('s3', endpoint_url='http://localhost:4566')


def test_put_object_filters_standard_metadata(mock_otel, mock_boto3_client):
    """Test that standard S3 metadata fields are filtered from custom metadata."""
    mock_boto3_client.put_object.return_value = {}
    
    client = S3Client(otel=mock_otel)
    metadata = {
        'ContentType': 'text/plain',
        'ContentLength': '100',  # Should be filtered
        'LastModified': '2024-01-01',  # Should be filtered
        'ETag': '"abc"',  # Should be filtered
        'custom-key': 'custom-value'  # Should be in Metadata
    }
    
    client.put_object('test-bucket', 'test-key', b'test content', metadata)
    
    call_args = mock_boto3_client.put_object.call_args
    # ContentType should be a top-level parameter
    assert call_args[1]['ContentType'] == 'text/plain'
    # Only custom metadata should be in Metadata dict
    assert call_args[1]['Metadata'] == {'custom-key': 'custom-value'}
    # Standard fields should not be in Metadata
    assert 'ContentLength' not in call_args[1]['Metadata']
    assert 'LastModified' not in call_args[1]['Metadata']
    assert 'ETag' not in call_args[1]['Metadata']
