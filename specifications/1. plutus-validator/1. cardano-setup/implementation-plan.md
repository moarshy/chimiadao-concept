---
date: 2025-10-04T19:25:59+08:00
researcher: Claude
git_commit: b8cf787333b75055d5dd46fbd2c9395dd4b245a1
branch: main
repository: catalyst-usecase-concept
topic: "Cardano Docker-Ready Setup Implementation Strategy"
tags: [implementation, strategy, cardano, docker, environment-variables, testnet, blockfrost, containerization]
status: complete
last_updated: 2025-10-04
last_updated_by: Claude
type: implementation_strategy
---

# Cardano Docker-Ready Setup Implementation Plan

## Overview

Enable full Docker deployment readiness for the plutus-validator service with complete Cardano testnet integration. This MVP focuses on making `docker compose up` work end-to-end with all necessary keys and environment variables properly configured, eliminating the current deployment blocker.

## Current State Analysis

### Key Discoveries:
- **Deployment Blocker**: `docker-compose.yml:74` references missing `./packages/plutus-validator/Dockerfile`
- **Backend Integration Complete**: FastAPI has full plutus-validator HTTP client at `packages/fastapi-backend/app/clients/plutus_validator.py:1`
- **Environment Variables Defined**: Docker Compose has proper env var setup at `docker-compose.yml:80-82`
- **Cardano Implementation Complete**: Full Blockfrost integration with testnet support at `packages/plutus-validator/src/PlutusValidator/Cardano.hs:41-109`
- **Limited Env Var Support**: Only `BLOCKFROST_API_KEY` configurable at `packages/plutus-validator/src/PlutusValidator/Config.hs:56-65`

### Current Stack Status:
- ✅ **PostgreSQL** (:5432) - Database with health checks and init scripts
- ✅ **IPFS** (:5001) - Decentralized storage with CORS configuration
- ✅ **Mol-ADT Service** (:3002) - Haskell molecular validation (has Dockerfile)
- ✅ **FastAPI Backend** (:8000) - Python orchestration service (has Dockerfile)
- ✅ **Next.js Frontend** (:3000) - React frontend (has Dockerfile)
- ❌ **Plutus Validator** (:3001) - **Missing Dockerfile blocks full stack deployment**

## What We're NOT Doing

- Creating new Cardano blockchain functionality (it's already complete)
- Changing the service architecture or API endpoints
- Building wallet software or custom testnet infrastructure
- Mainnet configuration (MVP is testnet-only)
- Smart contract deployment automation

## Implementation Approach

**3-Phase MVP Strategy**: Docker Containerization → Environment Integration → Setup Documentation

## Phase 1: Docker Containerization

### Overview
Create the missing Dockerfile to enable container deployment of the plutus-validator service, making `docker compose up` work end-to-end.

### Changes Required:

#### 1. Plutus Validator Dockerfile
**File**: `packages/plutus-validator/Dockerfile`
**Changes**: Create new Haskell multi-stage Docker build

**Implementation Requirements:**
- Multi-stage build: GHC compilation stage + minimal runtime stage
- Cabal build system with proper dependency layer caching
- Expose port 3001 with health check endpoint support
- Handle Haskell compilation time (90s start period already configured in docker-compose.yml:88)
- Configure working directory and entry point for `cabal run plutus-validator-service`
- Include curl for health checks as specified in docker-compose.yml:84
- Proper file permissions and non-root user setup for security

#### 2. Docker Ignore Configuration
**File**: `packages/plutus-validator/.dockerignore`
**Changes**: Create new ignore file for efficient builds

**Implementation Requirements:**
- Exclude build artifacts (dist-newstyle/, .stack-work/)
- Exclude documentation and test files not needed in container
- Include only source code and configuration files necessary for runtime
- Optimize build context size for faster Docker builds

### Success Criteria:

**Automated verification**
- [ ] `docker build packages/plutus-validator/` completes successfully
- [ ] `docker compose up plutus-validator` starts without errors
- [ ] Container health check passes at http://localhost:3001/health

**Manual Verification**
- [ ] Service responds to API requests when containerized
- [ ] Container logs show successful Cardano testnet connection
- [ ] Integration with other services (FastAPI backend) works properly

## Phase 2: Environment Variable Integration

### Overview
Enable full configuration override via environment variables, allowing runtime network selection and proper credential management.

### Changes Required:

#### 1. Enhanced Configuration Module
**File**: `packages/plutus-validator/src/PlutusValidator/Config.hs`
**Changes**: Extend environment variable support beyond just BLOCKFROST_API_KEY

**Implementation Requirements:**
- Add environment variable support for PORT, LOG_LEVEL, CARDANO_NETWORK
- Enable runtime network selection between Preview/Preprod testnets via CARDANO_NETWORK
- Update configWithEnv function to load all configuration fields from environment
- Add configuration validation to ensure required environment variables are present
- Include startup logging showing active network and configuration settings
- Maintain backward compatibility with existing defaultConfig for non-containerized usage

#### 2. Application Entry Point Update
**File**: `packages/plutus-validator/app/Main.hs`
**Changes**: Use environment-based configuration instead of hardcoded defaults

**Implementation Requirements:**
- Replace hardcoded `defaultConfig` with `configWithEnv` call at Main.hs:21
- Add startup validation that exits gracefully with helpful errors if configuration is invalid
- Include logging of loaded configuration (without sensitive API keys)
- Handle configuration loading errors with actionable error messages

#### 3. Environment Configuration Documentation
**File**: `packages/plutus-validator/src/PlutusValidator/Config.hs` (comments)
**Changes**: Document all supported environment variables

**Implementation Requirements:**
- Document expected environment variable names and formats
- Include examples of valid values for each configuration option
- Specify which variables are required vs optional
- Document network-specific configuration requirements

### Success Criteria:

**Automated verification**
- [ ] Environment variables override default configuration correctly
- [ ] Invalid environment values result in helpful error messages
- [ ] Service starts with different CARDANO_NETWORK values (preview, preprod)

**Manual Verification**
- [ ] Service logs show loaded configuration on startup
- [ ] Network selection works correctly via CARDANO_NETWORK environment variable
- [ ] Configuration validation catches missing required variables

## Phase 3: Complete Setup Documentation

### Overview
Provide comprehensive documentation for obtaining Blockfrost credentials and configuring the full Docker stack for development.

### Changes Required:

#### 1. Docker Setup Guide
**File**: `packages/plutus-validator/DOCKER_SETUP.md`
**Changes**: Create comprehensive setup guide for Docker deployment

**Implementation Requirements:**
- Step-by-step Blockfrost API key acquisition process
- Exact instructions for copying .env.sample to .env and configuring values
- Environment variable reference with all supported options
- Validation steps to verify Blockfrost connectivity before starting services
- Troubleshooting section for common Docker and Cardano connectivity issues
- Health check verification commands for confirming full stack operation

#### 2. Root-Level Setup Updates
**File**: `README.md` (root level)
**Changes**: Update development commands section to reflect Docker-ready setup

**Implementation Requirements:**
- Update development commands to include credential setup steps
- Reference the new Docker setup documentation
- Include validation commands for verifying full stack health
- Update troubleshooting section for Docker-specific issues

#### 3. Environment Sample Enhancement
**File**: `.env.sample`
**Changes**: Add missing environment variables for plutus-validator configuration

**Implementation Requirements:**
- Add BLOCKFROST_API_KEY with clear placeholder and instructions
- Include CARDANO_NETWORK option with valid values (preview, preprod)
- Document all plutus-validator environment variables
- Include comments explaining where to obtain API keys

### Success Criteria:

**Automated verification**
- [ ] Documentation build and formatting check passes
- [ ] All referenced commands and file paths are accurate

**Manual Verification**
- [ ] New developer can complete setup in under 30 minutes following documentation
- [ ] Clear error messages when Blockfrost API key is missing or invalid
- [ ] Full stack health verification works as documented

## Performance Considerations

- **Docker Build Time**: Multi-stage build with dependency caching to minimize rebuild time
- **Service Startup**: Container start time should complete within 90 seconds (already configured in docker-compose.yml)
- **Health Check Efficiency**: Health endpoint should respond within 10 seconds as configured

## Migration Notes

- **Existing Development**: Local cabal run continues to work unchanged
- **Configuration Backward Compatibility**: hardcoded defaultConfig still works for non-Docker usage
- **No Database Changes**: This implementation requires no database migrations

## References
* Original ticket: `specifications/1. plutus-validator/1. cardano-setup/feature.md`
* Docker Compose configuration: `docker-compose.yml:72-93`
* Current implementation: `packages/plutus-validator/src/PlutusValidator/Config.hs:56-65`
* Backend integration: `packages/fastapi-backend/app/clients/plutus_validator.py:1`