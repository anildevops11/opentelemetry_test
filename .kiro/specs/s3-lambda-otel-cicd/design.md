# Design Document: S3 Lambda OpenTelemetry CI/CD Pipeline

## Overview

This design describes a Python-based AWS Lambda function that processes files from S3 with OpenTelemetry instrumentation for distributed tracing. The system uses Terraform for infrastructure as code, Docker for local development, and GitHub Actions for CI/CD automation.

The architecture follows serverless best practices with event-driven processing, comprehensive observability, and automated deployment pipelines. The Lambda function is instrumented with OpenTelemetry to provide distributed tracing, enabling monitoring and debugging in production environments.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    S3[S3 Bucket] -->|Object Created Event| Lambda[Lambda Function]
    Lambda -->|Read Object| S3
    Lambda -->|Export Traces| OTEL[OpenTelemetry Collector]
    Lambda -->|Write Logs| CW[CloudWatch Logs]
    GH[GitHub Actions] -->|Deploy| TF[Terraform]
    TF -->|Create/Update| Lambda
    TF -->|Create/Update| S3
    Dev[Developer] -->|Test Locally| Docker[Docker Container]
```

### Component Interaction Flow

1. File uploaded to S3 bucket triggers S3 event notification
2. S3 event invokes Lambda function with event metadata
3. Lambda function creates OpenTelemetry root span
4. Lambda reads file from S3 (child span created)
5. Lambda processes file content (child span created)
6. Lambda exports traces to OpenTelemetry backend
7. Lambda writes structured logs to CloudWatch
8. Lambda returns success/failure response

### Deployment Flow

1. Developer pushes code to GitHub repository
2. GitHub Actions CI pipeline runs tests and linting
3. CI pipeline builds Lambda deployment package
4. CD pipeline runs Terraform to deploy infrastructure
5. Terraform creates/updates Lambda function and S3 bucket
6. CD pipeline verifies deployment success

## Components and Interfaces

### Lambda Handler Function

**Purpose**: Main entry point for Lambda execution, orchestrates file processing and tracing.

**Interface**:
```python
def lambda_handler(event: Dict[str, Any], context: LambdaContext) -> Dict[str, Any]:
    """
    AWS Lambda handler function.
    
    Args:
        event: S3 event notification containing bucket and object key
        context: Lambda context object with runtime information
        
    Returns:
        Response dictionary with statusCode and body
    """
```

**Responsibilities**:
- Parse S3 event to extract bucket name and object key
- Initialize OpenTelemetry tracer and create root span
- Delegate to file processor for business logic
- Handle exceptions and return appropriate status codes
- Export traces before function completion

### S3 File Processor

**Purpose**: Reads and processes files from S3 bucket.

**Interface**:
```python
class S3FileProcessor:
    def __init__(self, s3_client: boto3.client, tracer: Tracer):
        """Initialize processor with S3 client and tracer."""
        
    def process_file(self, bucket: str, key: str) -> ProcessingResult:
        """
        Read and process file from S3.
        
        Args:
            bucket: S3 bucket name
            key: S3 object key
            
        Returns:
            ProcessingResult with success status and metadata
            
        Raises:
            S3FileNotFoundError: If file does not exist
            InvalidFileContentError: If file content is invalid
        """
```

**Responsibilities**:
- Create child span for S3 read operation
- Download file content from S3
- Validate file content
- Execute processing logic
- Record span attributes (file size, processing duration)
- Handle S3 errors with retries

### OpenTelemetry Instrumentation

**Purpose**: Provides distributed tracing for Lambda function execution.

**Interface**:
```python
class OpenTelemetryInstrumentor:
    def __init__(self, service_name: str, exporter_endpoint: str):
        """Initialize OpenTelemetry with service name and exporter."""
        
    def get_tracer(self) -> Tracer:
        """Get configured tracer instance."""
        
    def create_span(self, name: str, attributes: Dict[str, Any]) -> Span:
        """Create a new span with attributes."""
        
    def export_traces(self) -> None:
        """Force export of pending traces."""
```

**Responsibilities**:
- Initialize OpenTelemetry SDK with trace provider
- Configure trace exporter (OTLP or CloudWatch)
- Create and manage trace spans
- Add span attributes for context (bucket, key, file size)
- Record exceptions as span events
- Export traces to backend

### Configuration Manager

**Purpose**: Manages environment variables and configuration.

**Interface**:
```python
class Config:
    """Configuration loaded from environment variables."""
    
    @property
    def otel_service_name(self) -> str:
        """OpenTelemetry service name."""
        
    @property
    def otel_exporter_endpoint(self) -> str:
        """OpenTelemetry exporter endpoint."""
        
    @property
    def log_level(self) -> str:
        """Logging level (INFO, DEBUG, ERROR)."""
        
    @property
    def max_file_size_mb(self) -> int:
        """Maximum file size to process in MB."""
```

**Responsibilities**:
- Load configuration from environment variables
- Provide default values for optional settings
- Validate required configuration is present
- Expose configuration as typed properties

### Logger

**Purpose**: Structured logging with JSON format for CloudWatch.

**Interface**:
```python
def setup_logger(log_level: str) -> logging.Logger:
    """
    Configure structured JSON logger.
    
    Args:
        log_level: Logging level (INFO, DEBUG, ERROR)
        
    Returns:
        Configured logger instance
    """
```

**Responsibilities**:
- Configure Python logging with JSON formatter
- Add context fields (request_id, function_name)
- Write logs to stdout (captured by CloudWatch)
- Include trace context in log entries

## Data Models

### S3 Event Structure

```python
@dataclass
class S3Event:
    """Parsed S3 event notification."""
    bucket_name: str
    object_key: str
    event_time: datetime
    event_name: str
    object_size: int
    
    @classmethod
    def from_lambda_event(cls, event: Dict[str, Any]) -> 'S3Event':
        """Parse Lambda event into S3Event."""
```

### Processing Result

```python
@dataclass
class ProcessingResult:
    """Result of file processing operation."""
    success: bool
    file_size: int
    processing_duration_ms: float
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
```

### Lambda Response

```python
@dataclass
class LambdaResponse:
    """Lambda function response."""
    status_code: int
    body: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to Lambda response format."""
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: S3 Event Parsing Correctness

*For any* valid S3 event structure conforming to AWS S3 event notification schema, the event parser should correctly extract the bucket name and object key without errors.

**Validates: Requirements 1.2**

### Property 2: S3 Read Operation Invocation

*For any* parsed S3 event with valid bucket and key, the file processor should invoke the S3 client to read the object with the correct bucket name and object key parameters.

**Validates: Requirements 1.3**

### Property 3: Malformed Event Error Handling

*For any* S3 event missing required fields (bucket name or object key), the Lambda handler should return a failure status code (4xx or 5xx) and log an error message.

**Validates: Requirements 1.4**

### Property 4: Success Response Format

*For any* successful file processing operation, the Lambda handler should return a response with status code 200 and a body containing success information.

**Validates: Requirements 1.5**

### Property 5: File Content Validation Execution

*For any* file content retrieved from S3, the file processor should execute validation logic before processing the content.

**Validates: Requirements 2.1**

### Property 6: Valid File Processing

*For any* valid file content that passes validation, the processor should execute the business logic and produce a processing result without raising exceptions.

**Validates: Requirements 2.2**

### Property 7: Invalid Content Error Logging

*For any* invalid or corrupted file content, the processor should log an error message containing details about the validation failure.

**Validates: Requirements 2.3**

### Property 8: File Size Limit Handling

*For any* file with size up to 6MB, the Lambda function should successfully read and process the file without memory errors.

**Validates: Requirements 2.5**

### Property 9: Root Span Creation

*For any* Lambda function invocation, the OpenTelemetry instrumentation should create exactly one root trace span at the start of execution.

**Validates: Requirements 3.1**

### Property 10: Child Span Hierarchy

*For any* S3 operation (read, write) performed during Lambda execution, the OpenTelemetry instrumentation should create a child span under the root span.

**Validates: Requirements 3.2**

### Property 11: Span Attribute Recording

*For any* file processing operation, the trace span should include attributes for file size (in bytes) and processing duration (in milliseconds).

**Validates: Requirements 3.3**

### Property 12: Trace Export Invocation

*For any* completed Lambda execution, the trace exporter should be invoked to export the collected spans to the configured backend.

**Validates: Requirements 3.4**

### Property 13: Export Failure Resilience

*For any* trace export failure, the Lambda function should log the export error but continue execution and return the processing result without raising an exception.

**Validates: Requirements 3.5**

### Property 14: Exception Span Recording

*For any* exception raised during Lambda execution, the OpenTelemetry instrumentation should record the exception as a span event with exception type and message.

**Validates: Requirements 3.6**

### Property 15: Error Logging with Context

*For any* error occurring during Lambda execution, the logger should write an error log entry containing the S3 event details (bucket, key), error message, and stack trace.

**Validates: Requirements 8.1, 8.2**

### Property 16: Structured JSON Logging

*For any* log entry written by the Lambda function, the log output should be valid JSON with required fields (timestamp, level, message).

**Validates: Requirements 8.3**

### Property 17: Completion Metrics Logging

*For any* Lambda execution that completes (success or failure), the logger should write a log entry containing execution metrics including duration and processing result.

**Validates: Requirements 2.4, 8.4**

### Property 18: Retry with Exponential Backoff

*For any* AWS service call that fails with a retryable error, the Lambda function should retry the operation up to 3 times with exponential backoff delays between attempts.

**Validates: Requirements 8.5**

## Error Handling

### Error Categories

**S3 Errors**:
- `NoSuchKey`: File does not exist in bucket
- `AccessDenied`: Insufficient permissions to read file
- `InvalidObjectState`: Object is archived or in Glacier
- Strategy: Log error with context, return 404 or 403 status, do not retry

**Validation Errors**:
- `InvalidFileContentError`: File content fails validation
- `FileSizeLimitExceeded`: File exceeds 6MB limit
- Strategy: Log error with file details, return 400 status, do not retry

**Processing Errors**:
- `ProcessingException`: Business logic fails
- Strategy: Log error with stack trace, return 500 status, allow Lambda retry

**OpenTelemetry Errors**:
- `TraceExportError`: Failed to export traces
- Strategy: Log error, continue execution, do not fail Lambda

**Transient Errors**:
- `ServiceUnavailable`: AWS service temporarily unavailable
- `ThrottlingException`: Rate limit exceeded
- Strategy: Retry with exponential backoff (3 attempts), log all attempts

### Error Response Format

All error responses follow this structure:
```python
{
    "statusCode": <error_code>,
    "body": json.dumps({
        "error": "<error_type>",
        "message": "<error_message>",
        "request_id": "<lambda_request_id>"
    })
}
```

### Retry Configuration

- Maximum retry attempts: 3
- Initial backoff: 100ms
- Backoff multiplier: 2
- Maximum backoff: 1000ms
- Retryable errors: `ServiceUnavailable`, `ThrottlingException`, `RequestTimeout`

## Testing Strategy

### Dual Testing Approach

This project uses both unit testing and property-based testing to ensure comprehensive coverage:

- **Unit tests**: Verify specific examples, edge cases, and error conditions
- **Property tests**: Verify universal properties across all inputs using randomized test data

Both testing approaches are complementary and necessary. Unit tests catch concrete bugs with specific scenarios, while property tests verify general correctness across a wide range of inputs.

### Property-Based Testing

**Library**: `hypothesis` for Python

**Configuration**:
- Minimum 100 iterations per property test (due to randomization)
- Each property test references its design document property
- Tag format: `# Feature: s3-lambda-otel-cicd, Property N: <property_text>`

**Property Test Coverage**:
- Each correctness property listed above must be implemented as a single property-based test
- Property tests generate random valid and invalid inputs to verify behavior
- Property tests use mocked AWS services (S3, CloudWatch) to avoid external dependencies

**Example Property Test Structure**:
```python
from hypothesis import given, strategies as st

# Feature: s3-lambda-otel-cicd, Property 1: S3 Event Parsing Correctness
@given(st.builds(generate_valid_s3_event))
def test_s3_event_parsing_correctness(s3_event):
    """For any valid S3 event, parser extracts bucket and key correctly."""
    parsed = S3Event.from_lambda_event(s3_event)
    assert parsed.bucket_name == s3_event['Records'][0]['s3']['bucket']['name']
    assert parsed.object_key == s3_event['Records'][0]['s3']['object']['key']
```

### Unit Testing

**Framework**: `pytest`

**Unit Test Focus**:
- Specific examples demonstrating correct behavior
- Edge cases (empty files, maximum file size, special characters)
- Error conditions (missing permissions, network failures)
- Integration points between components (handler → processor → S3)

**Unit Test Coverage Goals**:
- Minimum 80% code coverage
- All error handling paths covered
- All configuration options tested

### Integration Testing

**Local Testing with Docker**:
- Use AWS Lambda Python base image
- Mount code as volume for rapid iteration
- Use LocalStack or moto for AWS service mocking
- Test complete Lambda invocation flow

**Test Data**:
- Sample S3 events with various file types
- Valid and invalid file content
- Edge cases (empty files, large files, special characters)

### CI/CD Testing

**GitHub Actions CI Pipeline**:
- Run unit tests with pytest
- Run property tests with hypothesis
- Generate coverage report
- Run linting (flake8, black, mypy)
- Fail pipeline if coverage < 80% or any test fails

**Deployment Verification**:
- Deploy to staging environment first
- Run smoke tests against deployed Lambda
- Verify OpenTelemetry traces are exported
- Promote to production only if all checks pass

## Infrastructure Components

### Terraform Configuration Structure

**Main Configuration** (`main.tf`):
```hcl
terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  backend "s3" {
    bucket = "terraform-state-bucket"
    key    = "s3-lambda-otel/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
}

# S3 Bucket for file processing
resource "aws_s3_bucket" "processing_bucket" {
  bucket = var.bucket_name
}

# S3 Bucket notification to Lambda
resource "aws_s3_bucket_notification" "bucket_notification" {
  bucket = aws_s3_bucket.processing_bucket.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.file_processor.arn
    events              = ["s3:ObjectCreated:*"]
  }

  depends_on = [aws_lambda_permission.allow_s3]
}

# Lambda Function
resource "aws_lambda_function" "file_processor" {
  filename         = "lambda_deployment.zip"
  function_name    = "s3-file-processor"
  role            = aws_iam_role.lambda_role.arn
  handler         = "app.lambda_handler"
  runtime         = "python3.11"
  timeout         = 60
  memory_size     = 512
  source_code_hash = filebase64sha256("lambda_deployment.zip")

  environment {
    variables = {
      OTEL_SERVICE_NAME           = "s3-file-processor"
      OTEL_EXPORTER_OTLP_ENDPOINT = var.otel_endpoint
      LOG_LEVEL                   = var.log_level
    }
  }
}

# Lambda permission for S3 to invoke
resource "aws_lambda_permission" "allow_s3" {
  statement_id  = "AllowS3Invoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.file_processor.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.processing_bucket.arn
}

# IAM Role for Lambda
resource "aws_iam_role" "lambda_role" {
  name = "s3-file-processor-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

# IAM Policy for Lambda
resource "aws_iam_role_policy" "lambda_policy" {
  name = "s3-file-processor-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject"
        ]
        Resource = "${aws_s3_bucket.processing_bucket.arn}/*"
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}
```

**Variables** (`variables.tf`):
```hcl
variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "us-east-1"
}

variable "bucket_name" {
  description = "S3 bucket name for file processing"
  type        = string
}

variable "otel_endpoint" {
  description = "OpenTelemetry collector endpoint"
  type        = string
}

variable "log_level" {
  description = "Logging level"
  type        = string
  default     = "INFO"
}
```

**Outputs** (`outputs.tf`):
```hcl
output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = aws_lambda_function.file_processor.arn
}

output "s3_bucket_name" {
  description = "Name of the S3 bucket"
  value       = aws_s3_bucket.processing_bucket.id
}

output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.file_processor.function_name
}
```

### Docker Configuration

**Dockerfile**:
```dockerfile
FROM public.ecr.aws/lambda/python:3.11

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app.py ${LAMBDA_TASK_ROOT}

CMD ["app.lambda_handler"]
```

**Local Testing**:
```bash
docker build -t s3-lambda-otel .
docker run -p 9000:8080 \
  -e AWS_ACCESS_KEY_ID=test \
  -e AWS_SECRET_ACCESS_KEY=test \
  -e OTEL_SERVICE_NAME=s3-file-processor \
  s3-lambda-otel
```

### GitHub Actions Workflow

**CI Pipeline** (`.github/workflows/ci.yml`):
- Trigger: Push to any branch
- Steps: Install dependencies → Run tests → Run linting → Build package
- Artifacts: Test coverage report, deployment package

**CD Pipeline** (`.github/workflows/cd.yml`):
- Trigger: CI success on main branch
- Steps: Configure AWS credentials → Run Terraform plan → Apply Terraform → Verify deployment
- Environment: Production (requires approval)

## Dependencies

### Python Dependencies

**Core**:
- `boto3`: AWS SDK for S3 operations
- `opentelemetry-api`: OpenTelemetry API
- `opentelemetry-sdk`: OpenTelemetry SDK
- `opentelemetry-exporter-otlp`: OTLP trace exporter

**Development**:
- `pytest`: Unit testing framework
- `hypothesis`: Property-based testing
- `moto`: AWS service mocking
- `pytest-cov`: Coverage reporting
- `black`: Code formatting
- `flake8`: Linting
- `mypy`: Type checking

### AWS Resources

- AWS Lambda (Python 3.11 runtime)
- Amazon S3 (file storage)
- AWS IAM (permissions)
- Amazon CloudWatch Logs (logging)
- Terraform (infrastructure as code)

### External Services

- OpenTelemetry Collector or compatible backend (Jaeger, Zipkin, AWS X-Ray)
- GitHub (source control and CI/CD)

## Deployment Architecture

### Environments

**Development**:
- Local Docker container
- LocalStack for AWS services
- Local OpenTelemetry collector

**Staging**:
- Dedicated AWS account or isolated stack
- Real AWS services
- OpenTelemetry backend for testing

**Production**:
- Production AWS account
- High availability configuration
- Production OpenTelemetry backend

### Deployment Process

1. Developer pushes code to feature branch
2. CI pipeline runs tests and linting
3. Pull request created and reviewed
4. Merge to main branch triggers CD pipeline
5. CD pipeline deploys to staging
6. Automated smoke tests run against staging
7. Manual approval required for production
8. CD pipeline deploys to production
9. Verification tests confirm deployment success

### Rollback Strategy

- AWS SAM maintains previous stack versions
- Rollback command: `sam deploy --rollback`
- CloudWatch alarms trigger automatic rollback on errors
- Manual rollback available through AWS Console or CLI

## Security Considerations

### IAM Permissions

**Lambda Execution Role**:
- `s3:GetObject` on specific bucket only
- `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents`
- No delete or write permissions on S3

**Deployment Role**:
- CloudFormation stack management
- Lambda function deployment
- S3 bucket creation (infrastructure only)

### Secrets Management

- AWS credentials stored in GitHub Secrets
- OpenTelemetry endpoint configured via environment variables
- No hardcoded credentials in code or templates

### Network Security

- Lambda runs in AWS-managed VPC (no custom VPC required)
- S3 access via AWS internal network
- OpenTelemetry export over HTTPS

## Monitoring and Observability

### Metrics

**Lambda Metrics** (CloudWatch):
- Invocation count
- Error count
- Duration (p50, p99)
- Throttles

**Custom Metrics**:
- File processing success rate
- File size distribution
- Processing duration by file type

### Traces

**OpenTelemetry Traces**:
- End-to-end request flow
- S3 operation latency
- Processing duration breakdown
- Error traces with stack traces

### Logs

**CloudWatch Logs**:
- Structured JSON format
- Request ID for correlation
- Error logs with context
- Performance metrics

### Alerts

- Lambda error rate > 5%
- Lambda duration > 30 seconds
- S3 access denied errors
- OpenTelemetry export failures
