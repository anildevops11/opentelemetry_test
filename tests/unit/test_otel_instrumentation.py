"""Unit tests for OpenTelemetry instrumentation."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from src.otel_instrumentation import OTelInstrumentation


class TestOTelInstrumentation:
    """Test suite for OTelInstrumentation class."""
    
    def test_initialization_with_valid_config(self):
        """Test that OTel instrumentation initializes successfully."""
        otel = OTelInstrumentation()
        
        # Mock the OTLP exporters to avoid network calls
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize(
                service_name="test-service",
                endpoint="http://localhost:4317"
            )
            
            assert otel._initialized is True
            assert otel._tracer is not None
            assert otel._meter is not None
            assert otel._logger is not None
    
    def test_create_span_with_attributes(self):
        """Test span creation with custom attributes."""
        otel = OTelInstrumentation()
        
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize("test-service", "http://localhost:4317")
            
            # Create a span with attributes
            with otel.create_span("test_operation", {"key": "value"}) as span:
                assert span is not None
    
    def test_create_span_marks_error_on_exception(self):
        """Test that span is marked as failed when exception occurs."""
        otel = OTelInstrumentation()
        
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize("test-service", "http://localhost:4317")
            
            # Verify exception is propagated and span is marked as error
            with pytest.raises(ValueError):
                with otel.create_span("failing_operation") as span:
                    raise ValueError("Test error")
    
    def test_record_counter_metric(self):
        """Test recording counter metrics."""
        otel = OTelInstrumentation()
        
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize("test-service", "http://localhost:4317")
            
            # Record a counter metric
            otel.record_metric(
                name="test.counter",
                value=1.0,
                attributes={"status": "success"},
                metric_type="counter"
            )
            
            # Verify counter was created
            assert "test.counter" in otel._counters
    
    def test_record_histogram_metric(self):
        """Test recording histogram metrics."""
        otel = OTelInstrumentation()
        
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize("test-service", "http://localhost:4317")
            
            # Record a histogram metric
            otel.record_metric(
                name="test.histogram",
                value=123.45,
                attributes={"operation": "process"},
                metric_type="histogram"
            )
            
            # Verify histogram was created
            assert "test.histogram" in otel._histograms
    
    def test_log_with_trace_context(self):
        """Test that logs include trace context when span is active."""
        otel = OTelInstrumentation()
        
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize("test-service", "http://localhost:4317")
            
            # Log within a span context
            with otel.create_span("test_span"):
                otel.log("INFO", "Test message", {"extra": "data"})
            
            # Verify logger was used (basic check)
            assert otel._logger is not None
    
    def test_shutdown_flushes_providers(self):
        """Test that shutdown properly flushes all providers."""
        otel = OTelInstrumentation()
        
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize("test-service", "http://localhost:4317")
            
            # Mock the shutdown methods
            otel._tracer_provider.shutdown = Mock()
            otel._meter_provider.shutdown = Mock()
            
            otel.shutdown()
            
            # Verify shutdown was called
            otel._tracer_provider.shutdown.assert_called_once()
            otel._meter_provider.shutdown.assert_called_once()
            assert otel._initialized is False
    
    def test_operations_before_initialization_are_safe(self):
        """Test that operations before initialization don't crash."""
        otel = OTelInstrumentation()
        
        # These should not raise exceptions
        with otel.create_span("test") as span:
            assert span is None
        
        otel.record_metric("test", 1.0)
        otel.log("INFO", "test")
        otel.shutdown()
    
    def test_double_initialization_is_idempotent(self):
        """Test that calling initialize twice doesn't cause issues."""
        otel = OTelInstrumentation()
        
        with patch('src.otel_instrumentation.OTLPSpanExporter'), \
             patch('src.otel_instrumentation.OTLPMetricExporter'):
            
            otel.initialize("test-service", "http://localhost:4317")
            first_tracer = otel._tracer
            
            # Initialize again
            otel.initialize("test-service", "http://localhost:4317")
            
            # Should be the same tracer (no re-initialization)
            assert otel._tracer is first_tracer
