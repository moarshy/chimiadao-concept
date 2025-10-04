---
date: 2025-10-03T14:22:53+08:00
researcher: Claude
git_commit: 78a862d4ee7b8f8d69193c61dbec09bb1ec94261
branch: main
repository: catalyst-usecase-concept
topic: "FastAPI Backend Service Implementation Strategy"
tags: [implementation, strategy, fastapi, python, backend, chemistry, orchestration, microservices]
status: complete
last_updated: 2025-10-03
last_updated_by: Claude
type: implementation_strategy
---

# FastAPI Backend Service Implementation Plan

## Overview

Implementing the central orchestration service for ChimiaDAO's on-chain verifiable chemistry platform using FastAPI. The service coordinates between Next.js frontend and specialized Haskell services (mol-adt and plutus-validator) while managing data persistence across PostgreSQL and IPFS, enabling transparent chemical reaction validation and blockchain recording.

## Current State Analysis

### Key Discoveries:
- **Existing Services**: Both mol-adt (:3002) and plutus-validator (:3001) are fully implemented with comprehensive APIs at `packages/mol-adt/src/MolADT/API.hs:24-41` and `packages/plutus-validator/src/PlutusValidator/API.hs:27-41`
- **Data Contracts**: Well-defined request/response schemas in `packages/mol-adt/src/MolADT/Types.hs:29-47` and `packages/plutus-validator/src/PlutusValidator/Types.hs:20-58`
- **Service Patterns**: Existing health check and error handling patterns to follow from Haskell services
- **No Backend Code**: Zero existing Python/FastAPI implementation - complete greenfield development
- **No Infrastructure**: Missing Docker configuration, database schema, and service orchestration setup

### Constraints to Work Within:
- **Service Integration**: Must integrate with existing Haskell service APIs without modification
- **Port Allocation**: FastAPI backend assigned to :8000, with mol-adt on :3002 and plutus-validator on :3001
- **Docker Network**: Services communicate within Docker network without external authentication
- **UV Package Manager**: Must use UV for Python dependency management as specified in CLAUDE.md

## What We're NOT Doing

- **Chemical Algorithm Implementation**: All chemical logic handled by mol-adt service
- **Blockchain Transaction Logic**: Transaction building handled by plutus-validator service
- **Frontend Development**: User interface handled by separate Next.js service
- **IPFS Node Management**: Using existing IPFS node infrastructure
- **Cardano Node Operation**: Using existing testnet infrastructure via Blockfrost
- **Production Deployment**: Infrastructure management beyond Docker containerization
- **Service-to-Service Authentication**: Keeping services open within Docker network for development speed

## Implementation Approach

Build a stateless FastAPI orchestration service that provides unified REST APIs for the frontend while coordinating validation workflows across microservices. Use SQLModel with Alembic for type-safe database operations, FastAPI BackgroundTasks for async processing, and maintain separate error responses from each service for clarity.

## Phase 1: Core Infrastructure Setup

### Overview
Establish the foundational FastAPI service structure with database connectivity, basic health checks, and service discovery patterns.

### Changes Required:

#### 1. FastAPI Application Structure
**Files**: `packages/fastapi-backend/` (new directory structure)

**Implementation Requirements:**
- Create FastAPI application with automatic OpenAPI documentation
- Implement structured logging with correlation IDs for request tracing
- Configure CORS for frontend development server integration
- Set up environment-based configuration management using Pydantic Settings
- Implement graceful shutdown handling for database connections
- Create health check endpoints that verify downstream service connectivity
- Configure request/response middleware for monitoring and error handling
- Set up proper HTTP status code standards following REST principles

#### 2. Database Schema and Migrations
**Files**: `packages/fastapi-backend/alembic/` and `packages/fastapi-backend/app/models/`

**Implementation Requirements:**
- Define SQLModel classes for Users, ChemicalReactions, Molecules, and ValidationResults
- Implement proper foreign key relationships and indexes for query optimization
- Create Alembic migration system for schema version control
- Design audit trail fields (created_at, updated_at) for all entities
- Implement JSON field support for flexible chemical data storage
- Set up database connection pooling with proper timeout configurations
- Create database initialization scripts with sample data for development
- Design efficient indexes for common query patterns (user reactions, chemical formulas)

#### 3. Service Client Framework
**Files**: `packages/fastapi-backend/app/clients/`

**Implementation Requirements:**
- Create async HTTP clients for mol-adt and plutus-validator services using HTTPX
- Implement service discovery pattern with configurable endpoints via environment variables
- Build request/response transformation layer between Python Pydantic models and Haskell types
- Create health check integration that monitors downstream service availability
- Implement connection pooling and timeout management for reliable service communication
- Design error handling that preserves service-specific error context
- Add request correlation ID propagation for distributed tracing
- Build retry logic with exponential backoff for transient failures

### Success Criteria:

**Automated Verification**
- [ ] `uv run python -m pytest` passes all unit tests
- [ ] `uv run mypy app/` shows no type errors
- [ ] `uv run ruff check` shows no linting errors
- [ ] `alembic upgrade head` applies database migrations successfully
- [ ] Health endpoints return 200 status for all services

**Manual Verification**
- [ ] FastAPI service starts on :8000 with OpenAPI docs accessible
- [ ] Database connections established and tables created
- [ ] Service clients successfully communicate with mol-adt and plutus-validator
- [ ] Health check endpoints reflect accurate service status
- [ ] Structured logging appears with correlation IDs
- [ ] Environment configuration loads correctly for development

## Phase 2: Chemical Validation Pipeline

### Overview
Implement the core chemical reaction validation workflow that orchestrates mol-adt and plutus-validator services.

### Changes Required:

#### 1. Molecular Validation APIs
**Files**: `packages/fastapi-backend/app/routers/molecules.py`

**Implementation Requirements:**
- Create REST endpoints for single molecule validation using mol-adt service
- Implement real-time validation endpoint for live molecular drawing with <200ms response time
- Build molecular property calculation endpoints that call mol-adt property analysis
- Design request validation using Pydantic models matching mol-adt input schemas
- Transform mol-adt responses to frontend-compatible JSON format
- Implement error handling that preserves chemical validation context from mol-adt
- Add input sanitization for SMILES strings and SDF content
- Create endpoint for retrieving sample molecules from mol-adt service

#### 2. Chemical Reaction Workflow
**Files**: `packages/fastapi-backend/app/routers/reactions.py`

**Implementation Requirements:**
- Build reaction submission endpoint that coordinates mol-adt and plutus-validator
- Implement multi-step validation: molecules → reaction analysis → blockchain constraints
- Create reaction CRUD operations with proper user ownership validation
- Design async processing workflow using FastAPI BackgroundTasks for long-running validations
- Implement reaction status tracking (pending, processing, validated, failed)
- Build reaction debugging endpoints that expose detailed validation errors
- Create batch reaction import functionality for bulk chemical data processing
- Add reaction search and filtering capabilities by status, date, and chemical properties

#### 3. Service Orchestration Logic
**Files**: `packages/fastapi-backend/app/services/orchestration.py`

**Implementation Requirements:**
- Implement validation pipeline orchestrator that calls mol-adt then plutus-validator in sequence
- Create error aggregation system that collects errors from both services separately
- Build status management that tracks validation progress through multiple service calls
- Design rollback mechanisms for failed validations to maintain data consistency
- Implement circuit breaker pattern to handle service failures gracefully
- Create validation result caching to avoid redundant expensive service calls
- Build request transformation layer between frontend JSON and service-specific formats
- Add comprehensive error context preservation from all validation steps

### Success Criteria:

**Automated Verification**
- [ ] `uv run python -m pytest tests/test_molecules.py` passes all molecular validation tests
- [ ] `uv run python -m pytest tests/test_reactions.py` passes all reaction workflow tests
- [ ] API endpoints return proper HTTP status codes for success/failure scenarios
- [ ] Pydantic validation catches malformed chemical data inputs
- [ ] Service integration tests verify mol-adt and plutus-validator communication

**Manual Verification**
- [ ] Single molecule validation completes end-to-end from frontend to mol-adt service
- [ ] Real-time validation responds within 200ms for live molecular drawing
- [ ] Reaction submission workflow coordinates both services successfully
- [ ] Error responses clearly distinguish between mol-adt and plutus-validator failures
- [ ] Background task processing handles long-running validations without blocking
- [ ] Status tracking accurately reflects validation progress through pipeline

## Phase 3: Data Persistence and IPFS Integration

### Overview
Implement PostgreSQL database operations and IPFS storage integration for chemical data persistence with content verification.

### Changes Required:

#### 1. Database Operations Layer
**Files**: `packages/fastapi-backend/app/services/database.py`

**Implementation Requirements:**
- Create SQLModel service layer with async database operations using SQLAlchemy
- Implement proper database session management with FastAPI dependency injection
- Build user management operations: registration, authentication, profile management
- Create chemical reaction CRUD operations with user ownership validation
- Implement molecule storage and retrieval with chemical property indexing
- Design validation result persistence that stores service responses separately
- Add audit trail functionality that tracks all chemical data modifications
- Create database query optimization using proper indexing and relationship loading
- Implement transaction management for multi-table operations ensuring data consistency

#### 2. IPFS Storage Integration
**Files**: `packages/fastapi-backend/app/services/ipfs.py`

**Implementation Requirements:**
- Create async IPFS client using Python IPFS API for content addressing
- Implement chemical reaction data storage with structured JSON format
- Build content verification system that validates IPFS hash integrity
- Design data retrieval system with proper error handling for missing content
- Create IPFS pinning management for important chemical data persistence
- Implement garbage collection policies for temporary or test data
- Add IPFS content addressing for tamper-proof chemical data records
- Build backup and recovery mechanisms for critical reaction data
- Design efficient batching for multiple IPFS operations

#### 3. Data Consistency Management
**Files**: `packages/fastapi-backend/app/services/persistence.py`

**Implementation Requirements:**
- Implement atomic operations across PostgreSQL and IPFS storage
- Create rollback mechanisms for failed multi-system transactions
- Build data synchronization verification between database and IPFS
- Design conflict resolution for concurrent data modifications
- Implement referential integrity checks between database records and IPFS content
- Create data migration utilities for schema evolution
- Add data integrity validation that ensures IPFS hashes match content
- Build comprehensive backup coordination between PostgreSQL and IPFS systems

### Success Criteria:

**Automated Verification**
- [ ] `uv run python -m pytest tests/test_database.py` passes all database operation tests
- [ ] `uv run python -m pytest tests/test_ipfs.py` passes IPFS integration tests
- [ ] Database migrations apply and rollback correctly using `alembic`
- [ ] IPFS content verification detects tampered or missing data
- [ ] Data consistency checks validate PostgreSQL and IPFS synchronization

**Manual Verification**
- [ ] Chemical reaction data persists correctly across database and IPFS
- [ ] IPFS content addressing works end-to-end with hash verification
- [ ] Database queries perform within <100ms average response time requirement
- [ ] User data isolation prevents unauthorized access to reactions
- [ ] Data integrity maintained during service failures and recovery
- [ ] Backup and restore operations work correctly for both storage systems

## Phase 4: User Authentication and Authorization

### Overview
Implement JWT-based authentication system with user registration, login, and session management.

### Changes Required:

#### 1. User Authentication System
**Files**: `packages/fastapi-backend/app/auth/`

**Implementation Requirements:**
- Create JWT token generation and validation using python-jose library
- Implement password hashing using bcrypt for secure user credential storage
- Build user registration endpoint with email validation and password strength requirements
- Create login endpoint that returns JWT access tokens and refresh tokens
- Design token refresh mechanism for maintaining long-term user sessions
- Implement password reset functionality with secure token generation
- Add user profile management endpoints for account updates
- Create account activation system using email verification tokens

#### 2. Authorization and Security
**Files**: `packages/fastapi-backend/app/auth/dependencies.py`

**Implementation Requirements:**
- Build FastAPI security dependencies for JWT token validation
- Implement user authorization that ensures reaction ownership validation
- Create role-based access control system for future admin functionality
- Design rate limiting per authenticated user to prevent API abuse
- Add CORS configuration that allows frontend development while maintaining security
- Implement request size limits for chemical data uploads
- Create API key validation for potential third-party integrations
- Build session management with secure token storage and invalidation

#### 3. User Management APIs
**Files**: `packages/fastapi-backend/app/routers/users.py`

**Implementation Requirements:**
- Create user registration endpoint with comprehensive input validation
- Implement login endpoint that returns properly formatted JWT tokens
- Build user profile retrieval and update endpoints with authorization
- Design user dashboard endpoints showing reaction history and statistics
- Create user preference management for chemical data display options
- Implement user activity logging for audit and security purposes
- Add user account deletion with proper data cleanup procedures
- Build user search functionality for potential collaboration features

### Success Criteria:

**Automated Verification**
- [ ] `uv run python -m pytest tests/test_auth.py` passes all authentication tests
- [ ] JWT token validation correctly identifies valid and invalid tokens
- [ ] Password hashing and verification functions work correctly
- [ ] User authorization prevents unauthorized reaction access
- [ ] Rate limiting functions correctly throttle excessive requests

**Manual Verification**
- [ ] User registration and login workflow functions end-to-end from frontend
- [ ] JWT tokens properly authenticate API requests across all endpoints
- [ ] User session management works with token refresh functionality
- [ ] Authorization correctly restricts access to user-owned reactions
- [ ] Rate limiting prevents abuse while allowing normal usage patterns
- [ ] Password reset and account management functions work correctly

## Phase 5: Production Readiness and Monitoring

### Overview
Implement Docker containerization, comprehensive monitoring, and production-ready error handling.

### Changes Required:

#### 1. Docker Configuration and Deployment
**Files**: `docker-compose.yml`, `packages/fastapi-backend/Dockerfile`

**Implementation Requirements:**
- Create multi-stage Dockerfile optimized for production deployment with UV package manager
- Build docker-compose.yml that orchestrates all ChimiaDAO services with proper networking
- Implement container health checks for all services including dependency verification
- Configure environment variable management for development and production configurations
- Set up proper container resource limits for CPU and memory usage
- Create Docker network isolation between services while maintaining communication
- Add container logging configuration for centralized log aggregation
- Design deployment scripts for service startup and shutdown procedures

#### 2. Monitoring and Observability
**Files**: `packages/fastapi-backend/app/monitoring/`

**Implementation Requirements:**
- Implement Prometheus metrics for performance monitoring and alerting
- Create comprehensive health check endpoints that verify all dependencies
- Build structured logging system with correlation IDs for request tracing
- Design error tracking that captures and reports service failures
- Add performance monitoring for API endpoints with response time tracking
- Create service dependency monitoring that tracks mol-adt and plutus-validator health
- Implement database performance monitoring with query execution time tracking
- Build alerting system for critical service failures and performance degradation

#### 3. Error Handling and Resilience
**Files**: `packages/fastapi-backend/app/services/resilience.py`

**Implementation Requirements:**
- Implement comprehensive error handling that provides user-friendly error messages
- Create circuit breaker pattern for handling downstream service failures gracefully
- Build retry mechanisms with exponential backoff for transient failures
- Design graceful degradation when non-critical services are unavailable
- Implement proper HTTP status code responses for all error conditions
- Create error context preservation that maintains debugging information
- Add request validation error handling with clear correction suggestions
- Build comprehensive exception handling that prevents service crashes

### Success Criteria:

**Automated Verification**
- [ ] `docker-compose up` successfully starts all services with health checks passing
- [ ] `uv run python -m pytest tests/integration/` passes end-to-end integration tests
- [ ] Health check endpoints return proper status for all service dependencies
- [ ] Prometheus metrics endpoint exposes relevant performance data
- [ ] Error handling tests cover all major failure scenarios

**Manual Verification**
- [ ] Complete chemical reaction workflow functions end-to-end in Docker environment
- [ ] Service monitoring correctly identifies and reports service failures
- [ ] Error responses provide clear, actionable information for users
- [ ] Performance monitoring tracks response times and identifies bottlenecks
- [ ] Circuit breaker pattern handles service failures without cascading effects
- [ ] Container orchestration properly manages service startup and shutdown

## Performance Considerations

### Response Time Requirements
- **Single Reaction Validation**: <2s including all service calls (mol-adt + plutus-validator + database + IPFS)
- **Real-time Molecular Validation**: <200ms for live drawing feedback using mol-adt quick validation mode
- **Database Queries**: <100ms average with proper indexing on user_id, reaction status, and chemical formulas
- **IPFS Operations**: <500ms for storage and retrieval using local IPFS node

### Scalability Architecture
- **Concurrent Users**: Support 100 simultaneous users with 95th percentile response time <3s
- **Connection Pooling**: Optimize database connection pooling for high concurrent load
- **Service Client Pooling**: Manage HTTP connection pools for mol-adt and plutus-validator services
- **Caching Strategy**: Cache frequent validation results and molecular properties to reduce service calls

### Resource Management
- **Background Tasks**: Use FastAPI BackgroundTasks for async processing without blocking user requests
- **Memory Usage**: Optimize large chemical data structures for efficient memory usage
- **CPU Optimization**: Profile chemical validation workflows for performance bottlenecks
- **Disk I/O**: Optimize database queries and IPFS operations for minimal disk usage

## Migration Notes

### Development Environment Setup
- **New Python Environment**: Create fresh Python environment using UV package manager
- **Database Initialization**: Run Alembic migrations to create PostgreSQL schema from scratch
- **Service Dependencies**: Ensure mol-adt and plutus-validator services are running before FastAPI startup
- **IPFS Node**: Verify local IPFS node connectivity and proper configuration

### Configuration Migration
- **Environment Variables**: Define all required environment variables for service URLs and database connections
- **Service Discovery**: Configure service endpoints to match existing Haskell service ports
- **Docker Networking**: Ensure proper network configuration for inter-service communication
- **Database Connection**: Configure PostgreSQL connection with proper credentials and pooling

## References

* Original ticket: `specifications/2. fastapi-backend/0. initial-setup/feature.md`
* Mol-ADT API patterns: `packages/mol-adt/src/MolADT/API.hs:24-41`
* Plutus Validator API patterns: `packages/plutus-validator/src/PlutusValidator/API.hs:27-41`
* Haskell type definitions: `packages/mol-adt/src/MolADT/Types.hs:29-47`
* Service integration example: `packages/mol-adt/examples/test_api.py:16`
* Project architecture: `docs/microservice_user_flows.md:55-66`
* Academic foundation: `docs/arxiv_paper_summary.md`