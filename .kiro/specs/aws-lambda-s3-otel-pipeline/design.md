# Design Document: AWS Lambda S3 Processing Pipeline with OpenTelemetry

## Overview

This design describes a serverless file processing pipeline built on AWS Lambda, triggered by S3 events, with comprehensive OpenTelemetry instrumentation for observability. The system includes Docker support for local development, Infrastructure as Code for deployment, and GitHub Actions for CI/CD automation.

The architecture follows a simple event-driven pattern: files uploaded to S3 trigger Lambda execution, the Lambda function processes the file, writes output back to S3, and exports telemetry data (traces, metrics, logs) to an OpenTelemetry collector.

## Architecture

### High-Level Architecture

```mermaid
graph LR
    A[S3 Upload] -->|Event| B[Lambda Function]
    B -->|Read| C[S3 Input Bucket]
    B -->|Write| D[S3 Output Bucket]
    B -->|Telemetry| E[OTel Collector]
    E -->|Export| F[Backend: Jaeger/Prometheus]
    
    G[Developer] -->|Local Test| H[Docker Container]
    H -->|Emulated S3| I[LocalStack]
    H -->|Telemetry| J[Local OTel Collector]
    J -->|Traces| K[Jaeger UI]
```

### Component Architecture

```mermaid
graph TD
    A[Lambda Handler] --> B[OTel Instrumentation]
    A --> C[S3 Client]
    A --> D[File Processor]
    
    B --> E[Trace Provider]
    B --> F[Metrics Provider]
    B --> G[Log Handler]
    
    E --> H[Trace Exporter]
    F --> I[Metrics Exporter]
    G --> J[Log Exporter]
    
    H --> K[OTel Collector]
    I --> K
    J --> K
```

### Deployment Architecture

```mermaid
graph TD
    A[GitHub Repository] -->|Push| B[GitHub Actions]
    B -->|Run Tests| C[Test Suite]
    B -->|Build| D[Docker Image]
    B -->|Deploy| E[IaC: SAM/Terraform]
    
    E -->|Create| F[Lambda Function]
    E -->|Create| G[S3 Buckets]
    E -->|Create| H[IAM Roles]
    E -->|Configure| I[Event Notifications]
```

## Components and Interfaces

### 1. Lambda Handler (`lambda_handler.py`)

The main entry point for Lambda execution.

**Interface:**
```python
def lambda_handler(event: Dict[str, Any], context: LambdaContext) -> Dict[str, Any]:
    """
    AWS Lambda handler function.
    
    Args:
        event: S3 event notification containing bucket and object key
        context: Lambda context object
        
    Returns:
        Response dict with statusCode and body
        
    Raises:
        Exception: On unrecoverable errors
    """
```

**Responsibilities:**
- Parse S3 event notification
- Initialize OpenTelemetry instrumentation
- Coordinate file processing workflow
- Handle errors and return appropriate responses
- Export telemetry data

### 2. File Processor (`file_processor.py`)

Core business logic for file transformation.

**Interface:**
```python
class FileProcessor:
    def process(self, content: bytes, metadata: Dict[str, str]) -> bytes:
        """
        Transform file content.
        
        Args:
            content: Raw file bytes
            metadata: File metadata (content-type, etc.)
            
        Returns:
            Transformed file bytes
            
        Raises:
            UnsupportedFormatError: If file format is not supported
            ProcessingError: If transformation fails
        """
```

**Responsibilities:**
- Validate file format
- Apply transformation logic
- Preserve metadata
- Raise descriptive errors for unsupported formats

### 3. S3 Client (`s3_client.py`)

Wrapper around boto3 S3 operations with instrumentation.

**Interface:**
```python
class S3Client:
    def get_object(self, bucket: str, key: str) -> Tuple[bytes, Dict[str, str]]:
        """
        Retrieve object from S3.
        
        Args:
            bucket: S3 bucket name
            key: Object key
            
        Returns:
            Tuple of (content bytes, metadata dict)
            
        Raises:
            S3Error: On S3 operation failures
        """
    
    def put_object(self, bucket: str, key: str, content: bytes, 
                   metadata: Dict[str, str]) -> None:
        """
        Write object to S3.
        
        Args:
            bucket: S3 bucket name
            key: Object key
            content: Object content bytes
            metadata: Object metadata
            
        Raises:
            S3Error: On S3 operation failures
        """
```

**Responsibilities:**
- Execute S3 get/put operations
- Create spans for S3 operations
- Implement retry logic with exponential backoff
- Handle S3-specific errors

### 4. OpenTelemetry Instrumentation (`otel_instrumentation.py`)

Centralized OpenTelemetry setup and configuration.

**Interface:**
```python
class OTelInstrumentation:
    def initialize(self, service_name: str, endpoint: str) -> None:
        """
        Initialize OpenTelemetry providers.
        
        Args:
            service_name: Service name for telemetry
            endpoint: OTel collector endpoint
        """
    
    def create_span(self, name: str, attributes: Dict[str, Any] = None) -> Span:
        """
        Create a new trace span.
        
        Args:
            name: Span name
            attributes: Optional span attributes
            
        Returns:
            Span context manager
        """
    
    def record_metric(self, name: str, value: float, 
                     attributes: Dict[str, Any] = None) -> None:
        """
        Record a metric value.
        
        Args:
            name: Metric name
            value: Metric value
            attributes: Optional metric attributes
        """
    
    def shutdown(self) -> None:
        """Flush and shutdown all providers."""
```

**Responsibilities:**
- Initialize trace, metrics, and log providers
- Configure exporters (OTLP)
- Provide span creation API
- Provide metrics recording API
- Ensure proper shutdown and flushing

### 5. Configuration (`config.py`)

Environment-based configuration management.

**Interface:**
```python
class Config:
    @property
    def input_bucket(self) -> str:
        """S3 input bucket name."""
    
    @property
    def output_bucket(self) -> str:
        """S3 output bucket name."""
    
    @property
    def otel_endpoint(self) -> str:
        """OpenTelemetry collector endpoint."""
    
    @property
    def service_name(self) -> str:
        """Service name for telemetry."""
    
    @property
    def log_level(self) -> str:
        """Logging level."""
    
    def validate(self) -> None:
        """
        Validate required configuration.
        
        Raises:
            ConfigError: If required config is missing
        """
```

**Responsibilities:**
- Load configuration from environment variables
- Provide type-safe access to config values
- Validate required configuration on startup
- Fail fast with clear errors for missing config

## Data Models

### S3 Event Structure

```python
@dataclass
class S3Event:
    """Parsed S3 event notification."""
    bucket: str
    key: str
    size: int
    event_time: datetime
    event_name: str
```

### File Metadata

```python
@dataclass
class FileMetadata:
    """File metadata preserved during processing."""
    content_type: str
    original_key: str
    processed_at: datetime
    processor_version: str
```

### Processing Result

```python
@dataclass
class ProcessingResult:
    """Result of file processing operation."""
    success: bool
    input_key: str
    output_key: Optional[str]
    error: Optional[str]
    duration_ms: float
    file_size_bytes: int
```

### Telemetry Context

```python
@dataclass
class TelemetryContext:
    """Context for telemetry correlation."""
    trace_id: str
    span_id: str
    service_name: str
```

## Infrastructure as Code

### AWS SAM Template Structure

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Parameters:
  Environment:
    Type: String
    Default: dev
  OTelEndpoint:
    Type: String
    Description: OpenTelemetry collector endpoint

Resources:
  ProcessingFunction:
    Type: AWS::Serverless::Function
    Properties:
      Handler: lambda_handler.lambda_handler
      Runtime: python3.11
      Timeout: 300
      MemorySize: 512
      Environment:
        Variables:
          INPUT_BUCKET: !Ref InputBucket
          OUTPUT_BUCKET: !Ref OutputBucket
          OTEL_ENDPOINT: !Ref OTelEndpoint
          SERVICE_NAME: s3-file-processor
      Events:
        S3Event:
          Type: S3
          Properties:
            Bucket: !Ref InputBucket
            Events: s3:ObjectCreated:*
      Policies:
        - S3ReadPolicy:
            BucketName: !Ref InputBucket
        - S3WritePolicy:
            BucketName: !Ref OutputBucket
  
  InputBucket:
    Type: AWS::S3::Bucket
  
  OutputBucket:
    Type: AWS::S3::Bucket
```

### Terraform Alternative Structure

```hcl
resource "aws_lambda_function" "processor" {
  function_name = "s3-file-processor-${var.environment}"
  runtime       = "python3.11"
  handler       = "lambda_handler.lambda_handler"
  timeout       = 300
  memory_size   = 512
  
  environment {
    variables = {
      INPUT_BUCKET  = aws_s3_bucket.input.id
      OUTPUT_BUCKET = aws_s3_bucket.output.id
      OTEL_ENDPOINT = var.otel_endpoint
      SERVICE_NAME  = "s3-file-processor"
    }
  }
}

resource "aws_s3_bucket" "input" {
  bucket = "file-processor-input-${var.environment}"
}

resource "aws_s3_bucket_notification" "input_notification" {
  bucket = aws_s3_bucket.input.id
  
  lambda_function {
    lambda_function_arn = aws_lambda_function.processor.arn
    events              = ["s3:ObjectCreated:*"]
  }
}
```

## Docker Configuration

### Dockerfile

```dockerfile
FROM public.ecr.aws/lambda/python:3.11

# Copy requirements and install dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install -r requirements.txt

# Copy function code
COPY src/ ${LAMBDA_TASK_ROOT}/

# Set the CMD to your handler
CMD ["lambda_handler.lambda_handler"]
```

### Docker Compose for Local Development

```yaml
version: '3.8'

services:
  localstack:
    image: localstack/localstack:latest
    ports:
      - "4566:4566"
    environment:
      - SERVICES=s3,lambda
      - DEBUG=1
    volumes:
      - "./localstack-data:/tmp/localstack"
  
  otel-collector:
    image: otel/opentelemetry-collector:latest
    command: ["--config=/etc/otel-collector-config.yaml"]
    volumes:
      - ./otel-collector-config.yaml:/etc/otel-collector-config.yaml
    ports:
      - "4317:4317"  # OTLP gRPC
      - "4318:4318"  # OTLP HTTP
  
  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "16686:16686"  # Jaeger UI
      - "14250:14250"  # Jaeger gRPC
  
  lambda:
    build: .
    ports:
      - "9000:8080"
    environment:
      - INPUT_BUCKET=test-input
      - OUTPUT_BUCKET=test-output
      - OTEL_ENDPOINT=http://otel-collector:4317
      - SERVICE_NAME=s3-file-processor-local
      - AWS_ENDPOINT_URL=http://localstack:4566
    depends_on:
      - localstack
      - otel-collector
```

## GitHub Actions CI/CD Pipeline

### Workflow Structure

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-dev.txt
      
      - name: Run unit tests
        run: pytest tests/unit -v
      
      - name: Run property tests
        run: pytest tests/property -v --hypothesis-show-statistics
  
  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Build Docker image
        run: docker build -t s3-processor:${{ github.sha }} .
      
      - name: Test Docker image
        run: |
          docker run --rm s3-processor:${{ github.sha }} \
            python -c "import lambda_handler; print('OK')"
  
  deploy:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v3
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      
      - name: Deploy with SAM
        run: |
          sam build
          sam deploy --no-confirm-changeset --no-fail-on-empty-changeset
```


## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property 1: File Transformation Preserves Metadata

*For any* file content and metadata, when the File_Processor transforms the content, the output metadata should contain all original metadata fields.

**Validates: Requirements 2.2, 2.4**

### Property 2: Unsupported Formats Raise Errors

*For any* file content with an unsupported format, the File_Processor should raise a descriptive error that includes the format type.

**Validates: Requirements 2.5**

### Property 3: S3 Operations Create Child Spans

*For any* S3 operation (get_object or put_object), the OTel instrumentation should create a child span with the operation name and record its duration and status.

**Validates: Requirements 3.2, 3.4**

### Property 4: Error Spans Are Marked Failed

*For any* operation that raises an exception, the associated span should be marked with error status and include the exception details.

**Validates: Requirements 3.5**

### Property 5: Metrics Recorded for All Processing Events

*For any* file processing operation, the Metrics_Collector should record: (1) increment to files_processed counter, (2) processing duration in histogram, (3) file size in histogram. For failed operations, it should also increment the failures counter.

**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

### Property 6: Structured Logs Include Trace Context

*For any* log entry emitted when a trace is active, the log should be valid JSON and include both trace_id and span_id fields.

**Validates: Requirements 5.1, 5.2**

### Property 7: Error Logs Include Stack Traces

*For any* exception that occurs during processing, the Log_Handler should emit a log entry that includes the exception message and stack trace.

**Validates: Requirements 5.5**

### Property 8: Configuration Values Read from Environment

*For any* configuration property (input_bucket, output_bucket, otel_endpoint, service_name, log_level), the Config class should read the value from the corresponding environment variable.

**Validates: Requirements 10.1**

### Property 9: Missing Required Config Fails Fast

*For any* required configuration value that is missing from environment variables, calling Config.validate() should raise a ConfigError with a message identifying the missing variable.

**Validates: Requirements 10.6**

### Property 10: Retryable S3 Errors Trigger Exponential Backoff

*For any* S3 operation that fails with a retryable error (throttling, timeout), the S3Client should retry the operation with exponentially increasing delays between attempts.

**Validates: Requirements 11.1**

### Property 11: Processing Errors Are Logged and Propagated

*For any* error that occurs during file processing, the Lambda handler should log the error details and return a failure response that allows Lambda to retry.

**Validates: Requirements 11.2, 11.3**

### Property 12: File Processing Round Trip

*For any* valid file content, if we process it and then apply the inverse transformation, we should get back content that is equivalent to the original (this validates the transformation is reversible and correct).

**Validates: Requirements 2.2**

## Error Handling

### Error Categories

**1. Retryable Errors:**
- S3 throttling (429)
- S3 timeout errors
- Temporary network failures
- OTel collector unavailable

**Strategy:** Exponential backoff with jitter, max 3 retries

**2. Non-Retryable Errors:**
- S3 access denied (403)
- S3 object not found (404)
- Unsupported file format
- Invalid file content
- Configuration errors

**Strategy:** Log error, return failure, do not retry

**3. Fatal Errors:**
- Missing required configuration
- OTel initialization failure
- Python runtime errors

**Strategy:** Fail fast on startup, prevent Lambda from accepting requests

### Error Response Format

```python
{
    "statusCode": 500,
    "body": {
        "success": false,
        "error": "ProcessingError",
        "message": "Failed to process file: unsupported format",
        "trace_id": "abc123...",
        "request_id": "lambda-request-id"
    }
}
```

### Retry Configuration

```python
RETRY_CONFIG = {
    "max_attempts": 3,
    "base_delay": 1.0,  # seconds
    "max_delay": 10.0,  # seconds
    "exponential_base": 2,
    "jitter": True
}
```

### Error Logging

All errors must be logged with:
- Error type and message
- Stack trace
- Trace context (trace_id, span_id)
- Request context (S3 bucket, key)
- Timestamp

## Testing Strategy

### Dual Testing Approach

This project uses both unit tests and property-based tests for comprehensive coverage:

- **Unit tests**: Verify specific examples, edge cases, and integration points
- **Property tests**: Verify universal properties across randomized inputs

Both are complementary and necessary. Unit tests catch concrete bugs in specific scenarios, while property tests verify general correctness across a wide input space.

### Property-Based Testing

**Library:** Hypothesis (Python)

**Configuration:**
- Minimum 100 iterations per property test
- Each test tagged with feature name and property number
- Tag format: `# Feature: aws-lambda-s3-otel-pipeline, Property N: <property text>`

**Property Test Coverage:**
- File transformation correctness (Property 1, 2, 12)
- OpenTelemetry span lifecycle (Property 3, 4)
- Metrics recording (Property 5)
- Structured logging (Property 6, 7)
- Configuration management (Property 8, 9)
- Error handling and retries (Property 10, 11)

**Example Property Test:**

```python
from hypothesis import given, strategies as st
import pytest

# Feature: aws-lambda-s3-otel-pipeline, Property 1: File Transformation Preserves Metadata
@given(
    content=st.binary(min_size=1, max_size=1024),
    metadata=st.dictionaries(
        keys=st.text(min_size=1, max_size=20),
        values=st.text(min_size=1, max_size=100),
        min_size=1
    )
)
@pytest.mark.property_test
def test_transformation_preserves_metadata(content, metadata):
    processor = FileProcessor()
    result_content = processor.process(content, metadata)
    
    # Verify all original metadata keys are preserved
    for key in metadata:
        assert key in processor.last_metadata
        assert processor.last_metadata[key] == metadata[key]
```

### Unit Testing

**Framework:** pytest

**Coverage Areas:**
- Lambda handler integration with S3 and OTel
- S3 client operations with mocked boto3
- File processor with specific file formats
- Configuration validation with various env var combinations
- Error handling for specific error types
- Docker container startup and readiness

**Example Unit Test:**

```python
import pytest
from unittest.mock import Mock, patch
from lambda_handler import lambda_handler

def test_lambda_handler_processes_s3_event():
    """Test that Lambda handler correctly processes S3 event."""
    event = {
        "Records": [{
            "s3": {
                "bucket": {"name": "test-bucket"},
                "object": {"key": "test-file.txt"}
            }
        }]
    }
    context = Mock()
    
    with patch('lambda_handler.s3_client') as mock_s3:
        mock_s3.get_object.return_value = (b"test content", {})
        
        response = lambda_handler(event, context)
        
        assert response["statusCode"] == 200
        assert mock_s3.get_object.called
        assert mock_s3.put_object.called
```

### Integration Testing

**Local Testing with Docker Compose:**
1. Start LocalStack, OTel Collector, and Jaeger
2. Create test S3 buckets in LocalStack
3. Upload test files to trigger Lambda
4. Verify file processing output
5. Verify traces in Jaeger UI
6. Verify metrics in OTel Collector

**Test Script:**

```bash
#!/bin/bash
# integration-test.sh

# Start services
docker-compose up -d

# Wait for services to be ready
sleep 10

# Create S3 buckets
aws --endpoint-url=http://localhost:4566 s3 mb s3://test-input
aws --endpoint-url=http://localhost:4566 s3 mb s3://test-output

# Upload test file
echo "test content" > test.txt
aws --endpoint-url=http://localhost:4566 s3 cp test.txt s3://test-input/

# Invoke Lambda
curl -XPOST "http://localhost:9000/2015-03-31/functions/function/invocations" \
  -d @test-event.json

# Verify output file exists
aws --endpoint-url=http://localhost:4566 s3 ls s3://test-output/

# Check Jaeger for traces
curl http://localhost:16686/api/traces?service=s3-file-processor-local

echo "Integration test complete"
```

### Test Organization

```
tests/
├── unit/
│   ├── test_lambda_handler.py
│   ├── test_file_processor.py
│   ├── test_s3_client.py
│   ├── test_otel_instrumentation.py
│   └── test_config.py
├── property/
│   ├── test_transformation_properties.py
│   ├── test_telemetry_properties.py
│   ├── test_config_properties.py
│   └── test_error_handling_properties.py
├── integration/
│   ├── test_local_stack.py
│   └── test_docker_container.py
└── conftest.py  # Shared fixtures
```

### CI/CD Test Execution

**GitHub Actions runs:**
1. Unit tests (fast feedback)
2. Property tests with 100 iterations (thorough validation)
3. Docker build and smoke test
4. Integration tests with LocalStack (optional, can be slow)

**Test failure handling:**
- Any test failure stops the pipeline
- Property test failures include the failing example from Hypothesis
- Integration test failures include logs from all containers
