# ARGUS — Agentic Reliability & Governance Unified System

[![Tests](https://github.com/kevintestqa/ARGUS/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/kevintestqa/ARGUS/actions/workflows/tests.yml)

## Overview

ARGUS is an infrastructure assurance and testing platform designed to verify the configuration and operational state of deployed AWS infrastructure.

ARGUS uses independent validators to evaluate infrastructure against expected conditions and produce structured validation results.

Future versions may incorporate AI-assisted analysis to provide explanations and recommendations. Deterministic validation remains the source of truth.

## Project Objectives

- Verify the operational state of deployed AWS infrastructure.
- Identify infrastructure that does not meet expected conditions.
- Produce structured, actionable validation results.
- Separate infrastructure validation failures from execution errors.
- Provide an extensible and maintainable validation architecture.

## MVP Scope

The initial release focuses exclusively on AWS Elastic Container Service (ECS).

### Target Configuration Validation

ARGUS uses Pydantic to validate ECS target configuration identifiers:

- AWS region
- ECS cluster name
- ECS service name

Configuration validation rejects:

- Missing required identifiers
- Empty identifiers
- Whitespace-only identifiers
- Identifiers containing leading or trailing whitespace

### ECS Cluster Validation

- Verify that the requested cluster exists.
- Verify that the returned cluster matches the requested cluster.
- Verify that the cluster is ACTIVE.
- Handle AWS API exceptions.

### ECS Service Validation

- Verify that the requested service exists.
- Verify that the returned service matches the requested service.
- Verify that the service is ACTIVE.
- Verify that desired and running task counts match.
- Handle AWS API exceptions.
- Skip dependent validations when prerequisites are not satisfied.

### ECS Target Validation

`check_aws_ecs_target` validates a `TargetConfig` end to end. The cluster is checked first; if it does not pass, service and task count checks are reported as SKIP rather than as service errors.

### Malformed AWS Responses

If an AWS response is missing expected fields, ARGUS reports ERROR instead of crashing or guessing.

## Architecture

ARGUS follows a layered architecture that separates AWS API communication, validation logic, and execution orchestration.

```text
Execution Layer (Planned)
        |
        v
Checks Layer
        |
        +----> Client Layer ----> AWS API
        |
        +----> Validation Layer
        |
        v
Structured Validation Results
        |
        v
Reporting Layer (Planned)
```

### Client Layer

Responsible for communicating with AWS through the boto3 SDK.

The client layer retrieves infrastructure information without determining whether the infrastructure meets validation requirements.

### Validation Layer

Responsible for evaluating infrastructure information against expected conditions.

Validators do not communicate directly with AWS. This allows validation logic to be tested independently without requiring AWS credentials or deployed infrastructure.

### Checks Layer

Responsible for coordinating infrastructure retrieval and validation.

The checks layer also handles AWS API exceptions and manages dependencies between validation checks.

### Reporting Layer

Planned functionality responsible for presenting structured validation results to the user.

## Validation Results

Every validation returns a `CheckResult` (`argus/results.py`): an immutable Pydantic model with a `Status` enum, a human-readable reason, the raw `evidence` the decision was based on, and a UTC `checked_at` timestamp.

ARGUS uses four validation statuses.

| Status | Description |
|--------|-------------|
| PASS | Infrastructure meets the expected condition. |
| FAIL | Infrastructure does not meet the expected condition. |
| ERROR | An execution error prevents ARGUS from determining infrastructure state. |
| SKIP | A prerequisite for validation was not satisfied. |

### Example Validation Result

```json
{
    "resource_type": "ecs_cluster",
    "resource_id": "argus-dev-cluster",
    "status": "PASS",
    "reason": "ECS cluster exists and is ACTIVE",
    "evidence": {
        "clusterName": "argus-dev-cluster",
        "status": "ACTIVE"
    },
    "checked_at": "2026-11-27T15:04:05.123456Z"
}
```

Use `result.model_dump(mode="json")` to produce this JSON-friendly form.

### Independent Validation Results

ARGUS evaluates service state and task count consistency independently.

For example, an ECS service can be ACTIVE while its running task count does not match its desired task count.

```json
[
    {
        "resource_type": "ecs_service",
        "resource_id": "argus-dev-service",
        "status": "PASS",
        "reason": "ECS service exists and is ACTIVE"
    },
    {
        "resource_type": "ecs_service_task_count",
        "resource_id": "argus-dev-service",
        "status": "FAIL",
        "reason": "Expected 3 running tasks but found 2"
    }
]
```

This approach provides more precise diagnostic information than a single combined validation result.

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Application development |
| Pydantic | Configuration validation |
| boto3 | AWS SDK integration |
| botocore | AWS exception handling |
| pytest | Automated regression testing |
| pytest-bdd | Behavior-driven testing |
| unittest.mock | Dependency mocking and exception simulation |

## Getting Started

### Prerequisites

- Python 3.9 or later
- pip
- Python virtual environment

### Create a Virtual Environment

```bash
python3 -m venv .venv
```

### Activate the Virtual Environment

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install pydantic boto3 pytest pytest-bdd
```

## Running Tests

Run the complete regression suite from the ARGUS project directory.

```bash
python -m pytest -v
```

For condensed test output:

```bash
python -m pytest -q
```

The mocked AWS regression tests do not require AWS credentials or deployed AWS infrastructure.

## Engineering Principles

ARGUS follows the following engineering principles:

- Separation of concerns
- Single-responsibility validation functions
- Small, independently maintainable tests
- Deterministic validation
- Dependency injection
- Descriptive function and test names
- Meaningful comments and docstrings
- Explicit exception handling
- Efficient AWS API utilization

## Development Roadmap

### Phase 1 — AWS ECS MVP

- [x] ECS target configuration validation
- [x] Behavior-driven configuration tests
- [x] ECS cluster validation
- [x] ECS cluster API integration
- [x] AWS exception handling for cluster checks
- [x] Descriptive function naming convention
- [x] ECS service API integration and regression verification
- [x] ECS service validation and regression verification
- [x] ECS task count validation and regression verification
- [x] Dependent validation handling
- [x] Unified validation result interface
- [ ] Unified execution workflow
- [ ] Command-line interface
- [ ] Structured reporting
- [ ] Live AWS infrastructure verification

### Phase 2 — Infrastructure Validation Expansion

Potential future capabilities include:

- AWS EC2 validation
- AWS RDS validation
- AWS Lambda validation
- Infrastructure security configuration checks
- Additional operational reliability checks

### Phase 3 — AI-Assisted Analysis

Potential future capabilities include:

- Validation result summarization
- Failure analysis
- Infrastructure troubleshooting recommendations
- Context-aware explanations

AI-generated analysis will supplement deterministic validation rather than replace it.

## Known Limitations

- The MVP is limited to AWS ECS.
- Matching desired and running task counts does not guarantee application health or deployment stability.
- Task count validation reports FAIL while a rolling deployment is in progress, because running and desired counts temporarily differ.
- Validation results represent infrastructure state at the time of execution.
- ARGUS does not automatically remediate infrastructure failures.
- AI-assisted analysis is not part of the current MVP.

## Project Status

ARGUS is under active development.

ECS cluster, service, and task count validation are implemented with a mocked regression suite. A unified execution workflow and command-line interface are the next development milestones.