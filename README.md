# AWS Lambda S3 Processing Pipeline with OpenTelemetry

A serverless file processing pipeline built on AWS Lambda, triggered by S3 events, with comprehensive OpenTelemetry instrumentation for observability.

## Overview

This project implements an event-driven file processing system that:
- Automatically processes files uploaded to S3
- Transforms file content using configurable logic
- Exports distributed traces, metrics, and logs via OpenTelemetry
- Supports local development with Docker
- Deploys via Infrastructure as Code (AWS SAM)
- Automates CI/CD with GitHub Actions

## Features

- **Event-Driven Processing**: S3 upload events trigger Lambda execution
- **OpenTelemetry Observability**: Full instrumentation with traces, metrics, and structured logs
- **Local Development**: Docker Compose setup with LocalStack, Jaeger, and OTel Collector
- **Property-Based Testing**: Comprehensive test coverage using Hypothesis
- **Infrastructure as Code**: AWS SAM templates for reproducible deployments
- **CI/CD Automation**: GitHub Actions workflow for testing and deployment

## Prerequisites

- Python 3.11 or higher
- Docker and Docker Compose
- AWS CLI configured with credentials
- AWS account with Lambda and S3 permissions
- Git

## Quick Start

### Local Development Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd aws-lambda-s3-otel-pipeline
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

3. Run tests:
```bash
pytest tests/unit -v
pytest tests/property -v
```

4. Start local environment with Docker Compose:
```bash
docker-compose up -d
```

5. Access Jaeger UI for traces:
```bash
open http://localhost:16686
```

## Project Structure

```
.
├── src/                      # Lambda function source code
├── tests/
│   ├── unit/                 # Unit tests
│   ├── property/             # Property-based tests
│   └── integration/          # Integration tests
├── infrastructure/           # AWS SAM templates
├── .github/workflows/        # CI/CD workflows
├── requirements.txt          # Core dependencies
├── requirements-dev.txt      # Development dependencies
└── README.md                 # This file
```

## Testing

Run all tests:
```bash
pytest
```

Run specific test suites:
```bash
pytest tests/unit -v
pytest tests/property -v --hypothesis-show-statistics
pytest tests/integration -v
```

## Deployment

Deploy to AWS using SAM:
```bash
cd infrastructure
sam build
sam deploy --guided
```

## Configuration

The Lambda function is configured via environment variables:

- `INPUT_BUCKET`: S3 bucket for input files
- `OUTPUT_BUCKET`: S3 bucket for processed files
- `OTEL_ENDPOINT`: OpenTelemetry collector endpoint
- `SERVICE_NAME`: Service name for telemetry
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Architecture

The system follows an event-driven architecture:

1. File uploaded to S3 input bucket
2. S3 event triggers Lambda function
3. Lambda retrieves file, processes it, and writes output
4. OpenTelemetry exports traces, metrics, and logs
5. Jaeger/Prometheus backends visualize observability data

## Contributing

1. Create a feature branch
2. Make changes and add tests
3. Run test suite to ensure all tests pass
4. Submit a pull request

## License

[Add your license here]
