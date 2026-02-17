"""Unit tests for Config class."""

import os
import pytest
from src.config import Config, ConfigError


def test_config_loads_all_environment_variables(monkeypatch):
    """Test successful config loading with all env vars set."""
    monkeypatch.setenv('INPUT_BUCKET', 'test-input-bucket')
    monkeypatch.setenv('OUTPUT_BUCKET', 'test-output-bucket')
    monkeypatch.setenv('OTEL_ENDPOINT', 'http://localhost:4317')
    monkeypatch.setenv('SERVICE_NAME', 'test-service')
    monkeypatch.setenv('LOG_LEVEL', 'DEBUG')
    
    config = Config()
    
    assert config.input_bucket == 'test-input-bucket'
    assert config.output_bucket == 'test-output-bucket'
    assert config.otel_endpoint == 'http://localhost:4317'
    assert config.service_name == 'test-service'
    assert config.log_level == 'DEBUG'


def test_config_uses_default_values(monkeypatch):
    """Test that optional config uses default values."""
    monkeypatch.setenv('INPUT_BUCKET', 'test-input')
    monkeypatch.setenv('OUTPUT_BUCKET', 'test-output')
    monkeypatch.setenv('OTEL_ENDPOINT', 'http://localhost:4317')
    # Don't set SERVICE_NAME and LOG_LEVEL
    
    config = Config()
    
    assert config.service_name == 's3-file-processor'
    assert config.log_level == 'INFO'


def test_validate_succeeds_with_all_required_config(monkeypatch):
    """Test validation passes with all required config."""
    monkeypatch.setenv('INPUT_BUCKET', 'test-input')
    monkeypatch.setenv('OUTPUT_BUCKET', 'test-output')
    monkeypatch.setenv('OTEL_ENDPOINT', 'http://localhost:4317')
    
    config = Config()
    config.validate()  # Should not raise


def test_validate_fails_with_missing_input_bucket(monkeypatch):
    """Test validation fails when INPUT_BUCKET is missing."""
    monkeypatch.setenv('OUTPUT_BUCKET', 'test-output')
    monkeypatch.setenv('OTEL_ENDPOINT', 'http://localhost:4317')
    
    config = Config()
    
    with pytest.raises(ConfigError) as exc_info:
        config.validate()
    
    assert 'INPUT_BUCKET' in str(exc_info.value)
    assert 'Missing required environment variables' in str(exc_info.value)


def test_validate_fails_with_missing_output_bucket(monkeypatch):
    """Test validation fails when OUTPUT_BUCKET is missing."""
    monkeypatch.setenv('INPUT_BUCKET', 'test-input')
    monkeypatch.setenv('OTEL_ENDPOINT', 'http://localhost:4317')
    
    config = Config()
    
    with pytest.raises(ConfigError) as exc_info:
        config.validate()
    
    assert 'OUTPUT_BUCKET' in str(exc_info.value)


def test_validate_fails_with_missing_otel_endpoint(monkeypatch):
    """Test validation fails when OTEL_ENDPOINT is missing."""
    monkeypatch.setenv('INPUT_BUCKET', 'test-input')
    monkeypatch.setenv('OUTPUT_BUCKET', 'test-output')
    
    config = Config()
    
    with pytest.raises(ConfigError) as exc_info:
        config.validate()
    
    assert 'OTEL_ENDPOINT' in str(exc_info.value)


def test_validate_fails_with_multiple_missing_vars(monkeypatch):
    """Test validation fails with multiple missing required vars."""
    # Don't set any required vars
    
    config = Config()
    
    with pytest.raises(ConfigError) as exc_info:
        config.validate()
    
    error_msg = str(exc_info.value)
    assert 'INPUT_BUCKET' in error_msg
    assert 'OUTPUT_BUCKET' in error_msg
    assert 'OTEL_ENDPOINT' in error_msg


def test_config_properties_return_none_when_not_set(monkeypatch):
    """Test that properties return None when env vars are not set."""
    # Clear all env vars
    for key in ['INPUT_BUCKET', 'OUTPUT_BUCKET', 'OTEL_ENDPOINT']:
        monkeypatch.delenv(key, raising=False)
    
    config = Config()
    
    assert config.input_bucket is None
    assert config.output_bucket is None
    assert config.otel_endpoint is None
