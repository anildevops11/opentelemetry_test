"""OpenTelemetry instrumentation for AWS Lambda S3 pipeline.

This module provides centralized OpenTelemetry setup and configuration for
traces, metrics, and logs with OTLP export.
"""

from contextlib import contextmanager
from typing import Any, Dict, Optional
import logging

from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.trace import Status, StatusCode


class OTelInstrumentation:
    """Manages OpenTelemetry instrumentation for traces, metrics, and logs.
    
    Provides a centralized interface for creating spans, recording metrics,
    and emitting structured logs with trace correlation.
    """
    
    def __init__(self):
        """Initialize the instrumentation manager."""
        self._tracer_provider: Optional[TracerProvider] = None
        self._meter_provider: Optional[MeterProvider] = None
        self._tracer: Optional[trace.Tracer] = None
        self._meter: Optional[metrics.Meter] = None
        self._logger: Optional[logging.Logger] = None
        self._initialized = False
        
        # Metrics instruments (created after initialization)
        self._counters: Dict[str, metrics.Counter] = {}
        self._histograms: Dict[str, metrics.Histogram] = {}
    
    def initialize(self, service_name: str, endpoint: str) -> None:
        """Initialize OpenTelemetry providers with OTLP exporters.
        
        Sets up TracerProvider, MeterProvider, and structured logging with
        trace context correlation. All telemetry is exported to the specified
        OTLP endpoint.
        
        Args:
            service_name: Service name for telemetry identification
            endpoint: OTLP collector endpoint (e.g., "http://collector:4317")
        """
        if self._initialized:
            return
        
        # Create resource with service name
        resource = Resource.create({"service.name": service_name})
        
        # Initialize Tracer Provider
        self._tracer_provider = TracerProvider(resource=resource)
        trace_exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
        span_processor = BatchSpanProcessor(trace_exporter)
        self._tracer_provider.add_span_processor(span_processor)
        trace.set_tracer_provider(self._tracer_provider)
        self._tracer = trace.get_tracer(__name__)
        
        # Initialize Meter Provider
        metric_exporter = OTLPMetricExporter(endpoint=endpoint, insecure=True)
        metric_reader = PeriodicExportingMetricReader(metric_exporter)
        self._meter_provider = MeterProvider(
            resource=resource,
            metric_readers=[metric_reader]
        )
        metrics.set_meter_provider(self._meter_provider)
        self._meter = metrics.get_meter(__name__)
        
        # Initialize Logger with structured logging
        self._logger = logging.getLogger(service_name)
        self._logger.setLevel(logging.INFO)
        
        # Add handler if not already present
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '{"timestamp": "%(asctime)s", "level": "%(levelname)s", '
                '"message": "%(message)s", "logger": "%(name)s"}'
            )
            handler.setFormatter(formatter)
            self._logger.addHandler(handler)
        
        self._initialized = True
    
    @contextmanager
    def create_span(self, name: str, attributes: Optional[Dict[str, Any]] = None):
        """Create a new trace span as a context manager.
        
        Creates a span that automatically records duration and handles errors.
        The span is marked as failed if an exception occurs within the context.
        
        Args:
            name: Span name describing the operation
            attributes: Optional span attributes for additional context
            
        Yields:
            Span object that can be used to add events or update attributes
            
        Example:
            with otel.create_span("process_file", {"file.size": 1024}) as span:
                # Do work
                span.set_attribute("result", "success")
        """
        if not self._initialized or not self._tracer:
            # If not initialized, provide a no-op context
            yield None
            return
        
        span = self._tracer.start_span(name)
        
        # Set initial attributes
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        
        try:
            yield span
        except Exception as e:
            # Mark span as failed and record error details
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise
        finally:
            span.end()
    
    def record_metric(
        self, 
        name: str, 
        value: float, 
        attributes: Optional[Dict[str, Any]] = None,
        metric_type: str = "counter"
    ) -> None:
        """Record a metric value.
        
        Supports both counters (monotonically increasing values) and histograms
        (distribution of values). Metrics are automatically exported to the
        configured OTLP endpoint.
        
        Args:
            name: Metric name (e.g., "files.processed", "processing.duration")
            value: Metric value to record
            attributes: Optional metric attributes for dimensions
            metric_type: Type of metric - "counter" or "histogram"
        """
        if not self._initialized or not self._meter:
            return
        
        attrs = attributes or {}
        
        if metric_type == "counter":
            # Get or create counter
            if name not in self._counters:
                self._counters[name] = self._meter.create_counter(
                    name=name,
                    description=f"Counter for {name}"
                )
            self._counters[name].add(value, attrs)
        
        elif metric_type == "histogram":
            # Get or create histogram
            if name not in self._histograms:
                self._histograms[name] = self._meter.create_histogram(
                    name=name,
                    description=f"Histogram for {name}"
                )
            self._histograms[name].record(value, attrs)
    
    def log(
        self, 
        level: str, 
        message: str, 
        extra: Optional[Dict[str, Any]] = None
    ) -> None:
        """Emit a structured log with trace context.
        
        Logs include trace_id and span_id when a trace is active, enabling
        correlation between logs and traces.
        
        Args:
            level: Log level (INFO, WARNING, ERROR, etc.)
            message: Log message
            extra: Optional extra fields to include in structured log
        """
        if not self._initialized or not self._logger:
            return
        
        # Get current span context for trace correlation
        span = trace.get_current_span()
        span_context = span.get_span_context()
        
        log_data = extra or {}
        
        # Add trace context if available
        if span_context.is_valid:
            log_data['trace_id'] = format(span_context.trace_id, '032x')
            log_data['span_id'] = format(span_context.span_id, '016x')
        
        # Format message with extra data
        if log_data:
            import json
            formatted_message = f"{message} | {json.dumps(log_data)}"
        else:
            formatted_message = message
        
        # Emit log at appropriate level
        log_level = getattr(logging, level.upper(), logging.INFO)
        self._logger.log(log_level, formatted_message)
    
    def shutdown(self) -> None:
        """Flush and shutdown all OpenTelemetry providers.
        
        Ensures all pending telemetry data is exported before the process exits.
        Should be called at the end of Lambda execution.
        """
        if not self._initialized:
            return
        
        # Shutdown tracer provider (flushes pending spans)
        if self._tracer_provider:
            self._tracer_provider.shutdown()
        
        # Shutdown meter provider (flushes pending metrics)
        if self._meter_provider:
            self._meter_provider.shutdown()
        
        self._initialized = False
