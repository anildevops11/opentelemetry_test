# Implementation Plan: AWS Lambda S3 Processing Pipeline with OpenTelemetry

## Overview

This implementation plan breaks down the AWS Lambda S3 processing pipeline into discrete, incremental coding tasks. Each task builds on previous work, with testing integrated throughout to validate functionality early. The plan follows a bottom-up approach: core components first, then integration, then infrastructure and deployment automation.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create directory structure: `src/`, `tests/unit/`, `tests/property/`, `tests/integration/`, `infrastructure/`
  - Create `requirements.txt` with core dependencies: boto3, opentelemetry-api, opentelemetry-sdk, opentelemetry-exporter-otlp
  - Create `requirements-dev.txt` with test dependencies: pytest, hypothesis, pytest-cov, moto (for S3 mocking)
  - Create basic `README.md` with project description and setup instructions
  - _Requirements: 12.1, 12.2_

- [ ] 2. Implement configuration management
  - [x] 2.1 Create `src/config.py` with Config class
    - Implement properties for all config values (input_bucket, output_bucket, otel_endpoint, service_name, log_level)
    - Implement `validate()` method that checks required config and raises ConfigError
    - Use `os.environ.get()` for reading environment variables
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6_
  
  - [ ]* 2.2 Write property test for configuration
    - **Property 8: Configuration Values Read from Environment**
    - **Validates: Requirements 10.1**
  
  - [ ]* 2.3 Write property test for missing config validation
    - **Property 9: Missing Required Config Fails Fast**
    - **Validates: Requirements 10.6**
  
  - [ ]* 2.4 Write unit tests for Config class
    - Test successful config loading with all env vars set
    - Test validation failure with missing required config
    - Test default values for optional config
    - _Requirements: 10.1, 10.6_

- [ ] 3. Implement file processor core logic
  - [x] 3.1 Create `src/file_processor.py` with FileProcessor class
    - Implement `process(content: bytes, metadata: Dict) -> bytes` method
    - Add simple transformation logic (e.g., uppercase text, add prefix)
    - Validate file format and raise UnsupportedFormatError for unsupported types
    - Preserve metadata by storing it in instance variable
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_
  
  - [ ]* 3.2 Write property test for metadata preservation
    - **Property 1: File Transformation Preserves Metadata**
    - **Validates: Requirements 2.2, 2.4**
  
  - [ ]* 3.3 Write property test for unsupported formats
    - **Property 2: Unsupported Formats Raise Errors**
    - **Validates: Requirements 2.5**
  
  - [ ]* 3.4 Write property test for transformation round trip
    - **Property 12: File Processing Round Trip**
    - **Validates: Requirements 2.2**
  
  - [ ]* 3.5 Write unit tests for FileProcessor
    - Test transformation with valid text content
    - Test error handling for unsupported formats
    - Test edge case: empty file content
    - Test edge case: very large files
    - _Requirements: 2.2, 2.5_

- [x] 4. Checkpoint - Ensure core logic tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Implement OpenTelemetry instrumentation
  - [x] 5.1 Create `src/otel_instrumentation.py` with OTelInstrumentation class
    - Implement `initialize(service_name, endpoint)` to set up TracerProvider, MeterProvider, and LoggerProvider
    - Configure OTLP exporters for traces, metrics, and logs
    - Implement `create_span(name, attributes)` context manager
    - Implement `record_metric(name, value, attributes)` for counters and histograms
    - Implement `shutdown()` to flush all providers
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 4.1, 4.2, 4.3, 4.4, 4.5, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6_
  
  - [ ]* 5.2 Write property test for span creation on operations
    - **Property 3: S3 Operations Create Child Spans**
    - **Validates: Requirements 3.2, 3.4**
  
  - [ ]* 5.3 Write property test for error span marking
    - **Property 4: Error Spans Are Marked Failed**
    - **Validates: Requirements 3.5**
  
  - [ ]* 5.4 Write property test for metrics recording
    - **Property 5: Metrics Recorded for All Processing Events**
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
  
  - [ ]* 5.5 Write property test for structured logging with trace context
    - **Property 6: Structured Logs Include Trace Context**
    - **Validates: Requirements 5.1, 5.2**
  
  - [ ]* 5.6 Write property test for error logging
    - **Property 7: Error Logs Include Stack Traces**
    - **Validates: Requirements 5.5**
  
  - [ ]* 5.7 Write unit tests for OTelInstrumentation
    - Test initialization with valid config
    - Test span creation and attributes
    - Test metric recording (counters and histograms)
    - Test log emission with trace context
    - Test shutdown and flush
    - _Requirements: 3.1, 4.1, 5.1_

- [ ] 6. Implement S3 client with retry logic
  - [x] 6.1 Create `src/s3_client.py` with S3Client class
    - Implement `get_object(bucket, key)` with span creation
    - Implement `put_object(bucket, key, content, metadata)` with span creation
    - Add retry logic with exponential backoff for retryable errors
    - Distinguish between retryable and non-retryable S3 errors
    - Use boto3 client with proper error handling
    - _Requirements: 1.2, 1.4, 11.1, 11.4_
  
  - [ ]* 6.2 Write property test for S3 retry behavior
    - **Property 10: Retryable S3 Errors Trigger Exponential Backoff**
    - **Validates: Requirements 11.1**
  
  - [ ]* 6.3 Write unit tests for S3Client
    - Test successful get_object with mocked boto3
    - Test successful put_object with mocked boto3
    - Test retry on throttling error (429)
    - Test no retry on access denied (403)
    - Test edge case: missing file (404)
    - _Requirements: 1.2, 1.4, 11.1, 11.4_

- [~] 7. Checkpoint - Ensure component tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Implement Lambda handler
  - [~] 8.1 Create `src/lambda_handler.py` with lambda_handler function
    - Parse S3 event to extract bucket and key
    - Initialize Config and validate
    - Initialize OTelInstrumentation
    - Create root span for Lambda invocation
    - Use S3Client to get file from S3
    - Use FileProcessor to transform content
    - Use S3Client to put result back to S3
    - Record metrics for processing
    - Handle errors and return appropriate response
    - Call OTel shutdown before returning
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 11.2, 11.3_
  
  - [ ]* 8.2 Write property test for error handling
    - **Property 11: Processing Errors Are Logged and Propagated**
    - **Validates: Requirements 11.2, 11.3**
  
  - [ ]* 8.3 Write unit tests for lambda_handler
    - Test successful file processing with mocked S3 and FileProcessor
    - Test error handling for S3 get failure
    - Test error handling for processing failure
    - Test error handling for S3 put failure
    - Test edge case: malformed S3 event
    - Test edge case: malformed file content
    - _Requirements: 1.2, 1.4, 1.5, 11.2, 11.3, 11.5_

- [ ] 9. Create Dockerfile for Lambda
  - [~] 9.1 Create `Dockerfile` using AWS Lambda Python base image
    - Use `public.ecr.aws/lambda/python:3.11` as base
    - Copy `requirements.txt` and install dependencies
    - Copy `src/` directory to `${LAMBDA_TASK_ROOT}`
    - Set CMD to `lambda_handler.lambda_handler`
    - _Requirements: 6.1, 6.2, 6.3_
  
  - [ ]* 9.2 Write unit test for Docker container
    - Test that container includes all dependencies (imports work)
    - Test that lambda_handler is accessible
    - _Requirements: 6.2, 6.3, 6.4_

- [ ] 10. Create Docker Compose for local development
  - [~] 10.1 Create `docker-compose.yml` with all services
    - Add LocalStack service for S3 emulation
    - Add OpenTelemetry Collector service
    - Add Jaeger service for trace visualization
    - Add Lambda container service with environment variables
    - Configure networking between services
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_
  
  - [~] 10.2 Create `otel-collector-config.yaml` for OTel Collector
    - Configure OTLP receiver
    - Configure Jaeger exporter
    - Configure logging exporter for debugging
    - _Requirements: 9.3, 6.6_
  
  - [ ]* 10.3 Write integration test for local setup
    - Test that Lambda can process files from LocalStack S3
    - Test that traces appear in Jaeger
    - _Requirements: 9.5, 6.5, 6.6_

- [~] 11. Checkpoint - Ensure Docker setup works
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 12. Create Infrastructure as Code with AWS SAM
  - [~] 12.1 Create `infrastructure/template.yaml` SAM template
    - Define Lambda function resource with Python 3.11 runtime
    - Define input S3 bucket resource
    - Define output S3 bucket resource
    - Configure S3 event notification to trigger Lambda
    - Define IAM role with S3 read/write permissions
    - Add environment variables for config (buckets, OTel endpoint, service name)
    - Add parameters for environment and OTel endpoint
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
  
  - [~] 12.2 Create `infrastructure/samconfig.toml` for deployment config
    - Configure default parameters for dev environment
    - Configure stack name and region
    - _Requirements: 7.5_

- [ ] 13. Create GitHub Actions CI/CD workflow
  - [~] 13.1 Create `.github/workflows/ci-cd.yml` workflow file
    - Add test job: install dependencies, run unit tests, run property tests
    - Add build job: build Docker image, test image
    - Add deploy job: configure AWS credentials, run SAM deploy
    - Configure job dependencies (test → build → deploy)
    - Configure to trigger on push to main and pull requests
    - Add conditional deployment only on main branch
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7_

- [ ] 14. Create local testing script
  - [~] 14.1 Create `scripts/local-test.sh` integration test script
    - Start Docker Compose services
    - Wait for services to be ready
    - Create S3 buckets in LocalStack
    - Upload test file to input bucket
    - Invoke Lambda function
    - Verify output file exists in output bucket
    - Query Jaeger API for traces
    - Print test results
    - _Requirements: 9.5, 9.6_
  
  - [~] 14.2 Create `scripts/setup-local.sh` for initial setup
    - Install Python dependencies
    - Build Docker image
    - Start Docker Compose
    - Run initial health checks
    - _Requirements: 12.3_

- [ ] 15. Create comprehensive README documentation
  - [~] 15.1 Update `README.md` with complete documentation
    - Add prerequisites section (Python 3.11, Docker, AWS CLI, AWS account)
    - Add local development setup instructions
    - Add instructions for running tests locally
    - Add instructions for deploying to AWS
    - Add instructions for viewing traces in Jaeger
    - Document all environment variables and configuration options
    - Add example commands for common operations
    - Add troubleshooting section
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6, 12.7_

- [ ] 16. Create example test files and data
  - [~] 16.1 Create `examples/` directory with sample files
    - Add sample text file for testing
    - Add sample JSON file for testing
    - Add sample binary file for testing unsupported format
    - _Requirements: 2.2, 2.5_
  
  - [~] 16.2 Create `test-event.json` for local Lambda invocation
    - Create valid S3 event JSON for testing
    - _Requirements: 1.1_

- [~] 17. Final checkpoint - End-to-end validation
  - Run full test suite (unit + property + integration)
  - Test local Docker Compose setup end-to-end
  - Verify all documentation is accurate
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation throughout implementation
- Property tests validate universal correctness properties with 100+ iterations
- Unit tests validate specific examples and edge cases
- Integration tests validate the complete system working together
- The implementation follows a bottom-up approach: components → integration → infrastructure → automation
