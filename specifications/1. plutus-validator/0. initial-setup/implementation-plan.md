---
date: 2025-10-02T18:01:13+08:00
researcher: Claude
git_commit: 6dfb852a2e6d1fc1c07fb4445cd3aa85c1c4766b
branch: main
repository: catalyst-usecase-concept
topic: "Plutus Validator Service Initial Setup Implementation Strategy"
tags: [implementation, strategy, plutus-validator, haskell, blockchain, cardano, transaction-building, chemistry]
status: complete
last_updated: 2025-10-02
last_updated_by: Claude
type: implementation_strategy
---

# Plutus Validator Service Implementation Plan

## Overview

Implementing a Haskell-based transaction building service that creates unsigned Cardano transactions with CIP-68 metadata for validated chemical reactions. This service acts as a blockchain bridge for the existing molecular ADT service, focusing on transaction construction rather than re-implementing chemical validation logic.

## Current State Analysis

The ChimiaDAO project has a solid foundation with the molecular ADT service fully implemented and providing comprehensive chemical validation at port 3002. The Plutus validator service will complement this by handling blockchain-specific operations.

### Key Discoveries:
- **Established Patterns**: `packages/mol-adt/` provides complete templates for Cabal projects, Servant APIs, JSON types, and testing frameworks in `packages/mol-adt/mol-adt.cabal:1-115`
- **Service Architecture**: Port allocation convention has mol-adt=3002, so plutus-validator=3001 per project documentation
- **Integration Point**: HTTP client pattern demonstrated in `packages/mol-adt/examples/test_api.py:16-84` shows expected integration approach
- **Clean Slate**: No existing blockchain infrastructure means we can implement best practices from the start

### Technical Context:
- **Chemical Validation**: Handled by existing mol-adt service (no duplication needed)
- **Blockchain Operations**: Transaction building, CIP-68 metadata, Cardano integration (our responsibility)
- **Service Integration**: HTTP/JSON communication following established patterns

## What We're NOT Doing

To prevent scope creep and maintain clear separation of concerns:

- **Chemical validation logic** - This is handled by the mol-adt service
- **Wallet integration or private key management** - We only build unsigned transactions
- **Frontend components** - This is purely a backend service
- **Mainnet deployment** - Testnet focus for initial implementation
- **Complex multi-step reaction validation** - Single reaction transactions only
- **Advanced tokenomics or DeFi integration** - Basic transaction building only

## Implementation Approach

**Hybrid Architecture Strategy**: Create a transaction building service that consumes validated chemical data from mol-adt and produces unsigned Cardano transactions with CIP-68 metadata. This maximizes reuse of existing chemical validation while providing blockchain integration.

**Technology Decisions**:
- **Plutus LTS Version** for stability and reliability
- **Preview Testnet** for fastest development cycles
- **Custom CIP-68 Implementation** based on specification (no existing Haskell libraries found)
- **Single UTxO Strategy** for simplicity and clarity
- **Transaction Building Focus** trusting mol-adt chemical validation

## Phase 1: Project Foundation and Basic Structure

### Overview
Establish the Haskell project structure, dependencies, and basic service framework following the patterns established by the mol-adt service.

### Changes Required:

#### 1. Project Structure Setup
**Directory**: `packages/plutus-validator/`
**Changes**: Create complete Haskell project structure following mol-adt patterns

**Implementation Requirements:**
- Create Cabal project with library + executable structure mirroring `packages/mol-adt/mol-adt.cabal:1-115`
- Set up modular source structure under `src/PlutusValidator/` with API, Types, Config, Transaction modules
- Configure build system with appropriate GHC extensions (DataKinds, TypeOperators, OverloadedStrings)
- Include Plutus LTS dependencies and Cardano integration libraries
- Set up test framework using Tasty following `packages/mol-adt/test/Spec.hs:16-27` pattern
- Create application entry point in `app/Main.hs` with Warp server on port 3001

#### 2. Dependency Configuration
**File**: `packages/plutus-validator/plutus-validator.cabal`
**Changes**: Configure Plutus LTS and Cardano dependencies

**Implementation Requirements:**
- Include Plutus framework dependencies (specific LTS version to be determined during implementation)
- Add Cardano API libraries: cardano-api, cardano-ledger, plutus-ledger-api
- Include Servant framework for HTTP API consistency with mol-adt service
- Add HTTP client libraries (http-client, servant-client) for mol-adt integration
- Configure Aeson and generic JSON serialization libraries
- Include testing dependencies: tasty, tasty-hunit, tasty-quickcheck

#### 3. Basic Configuration Module
**File**: `packages/plutus-validator/src/PlutusValidator/Config.hs`
**Changes**: Service configuration following mol-adt patterns

**Implementation Requirements:**
- Define Config data type with port, host, log level, and blockchain-specific settings
- Set default port to 3001 (complementing mol-adt on 3002)
- Include Preview testnet configuration settings
- Add mol-adt service URL configuration for integration
- Provide default configuration function matching `packages/mol-adt/src/MolADT/Config.hs:8-25`
- Include blockchain-specific config: testnet magic, node socket path

#### 4. Basic Types Module
**File**: `packages/plutus-validator/src/PlutusValidator/Types.hs`
**Changes**: Core API request/response types with JSON serialization

**Implementation Requirements:**
- Define TransactionRequest type with validated chemical data from mol-adt
- Create TransactionResponse type with unsigned transaction and metadata
- Include CIP68Metadata type for chemical data metadata structure
- Add error types for blockchain-specific errors (network, validation, etc.)
- Implement Generic-based JSON serialization following `packages/mol-adt/src/MolADT/Types.hs:28-47`
- Create health check response type consistent with mol-adt pattern

### Success Criteria:

**Automated Verification**
- [ ] `make -C packages/plutus-validator build` succeeds without errors
- [ ] `cabal test` passes all basic project structure tests
- [ ] No linter errors when running style checks

**Manual Verification**
- [ ] Project structure matches mol-adt organization and conventions
- [ ] All modules compile successfully with proper imports
- [ ] Configuration loading works with default settings
- [ ] Basic types serialize/deserialize JSON correctly
- [ ] Test framework executes and reports results

## Phase 2: HTTP API Service Foundation

### Overview
Implement the HTTP service layer with health checks and basic endpoints, establishing the integration point for the Python backend.

### Changes Required:

#### 1. Servant API Definition
**File**: `packages/plutus-validator/src/PlutusValidator/API.hs`
**Changes**: Type-safe API definition using Servant DSL

**Implementation Requirements:**
- Define API routes following pattern in `packages/mol-adt/src/MolADT/API.hs:24-41`
- Include health check endpoint for service monitoring
- Add transaction building endpoint accepting validated chemical data
- Include transaction query endpoint for existing on-chain data
- Add metadata validation endpoint for CIP-68 compliance checking
- Implement server handler functions with proper error handling
- Use consistent JSON content-types and HTTP methods

#### 2. Service Entry Point
**File**: `packages/plutus-validator/app/Main.hs`
**Changes**: HTTP server with CORS and proper service startup

**Implementation Requirements:**
- Implement Warp server startup following `packages/mol-adt/app/Main.hs:15-38`
- Configure CORS policy for web frontend integration
- Add service startup logging with available endpoints
- Include graceful shutdown handling
- Set up health check endpoint availability logging
- Use configuration-based port setup (3001)

#### 3. mol-adt HTTP Client Integration
**File**: `packages/plutus-validator/src/PlutusValidator/Client.hs`
**Changes**: HTTP client for consuming mol-adt service data

**Implementation Requirements:**
- Create HTTP client for mol-adt service integration
- Implement functions to fetch validated molecular data from mol-adt
- Add error handling for network failures and service unavailability
- Include retry logic with exponential backoff for resilience
- Parse mol-adt JSON responses into internal types
- Provide connection health checking to mol-adt service
- Follow integration patterns from `packages/mol-adt/examples/test_api.py:16-84`

### Success Criteria:

**Automated Verification**
- [ ] `make -C packages/plutus-validator build` succeeds with HTTP service
- [ ] API endpoint tests pass using Wai.Test framework
- [ ] HTTP client integration tests work with running mol-adt service
- [ ] No linter errors in API or client modules

**Manual Verification**
- [ ] Service starts successfully on port 3001 and responds to health checks
- [ ] HTTP client successfully communicates with mol-adt service on port 3002
- [ ] API endpoints return appropriate JSON responses for test requests
- [ ] CORS policy allows frontend integration without browser errors
- [ ] Service integrates with existing development workflow

## Phase 3: CIP-68 Metadata Implementation

### Overview
Implement CIP-68 metadata generation for chemical data, creating the bridge between validated molecular structures and blockchain-compliant metadata format.

### Changes Required:

#### 1. CIP-68 Metadata Module
**File**: `packages/plutus-validator/src/PlutusValidator/CIP68.hs`
**Changes**: Custom implementation of CIP-68 metadata standard for chemical data

**Implementation Requirements:**
- Research and implement CIP-68 metadata specification for chemical data encoding
- Define metadata structure for molecular formulas, reaction data, and IPFS references
- Create functions to convert mol-adt response data into CIP-68 compliant format
- Implement metadata size optimization to minimize transaction fees
- Add validation functions to ensure metadata compliance with CIP-68 standard
- Include versioning strategy for metadata format evolution
- Handle edge cases for complex molecular structures and reaction data

#### 2. IPFS Integration Planning
**File**: `packages/plutus-validator/src/PlutusValidator/Storage.hs`
**Changes**: IPFS hash handling and content referencing

**Implementation Requirements:**
- Define IPFS content hash types for chemical data storage
- Create placeholder functions for IPFS integration (actual IPFS service to be implemented later)
- Implement content hash validation and format verification
- Add functions to generate IPFS references for inclusion in CIP-68 metadata
- Plan for future IPFS service integration architecture
- Include error handling for IPFS unavailability scenarios

#### 3. Enhanced API Types
**File**: `packages/plutus-validator/src/PlutusValidator/Types.hs`
**Changes**: Extended types for metadata and transaction building

**Implementation Requirements:**
- Add CIP-68 metadata types with proper JSON serialization
- Extend TransactionRequest to include IPFS hash requirements
- Create metadata validation result types for API responses
- Include transaction size estimation types for fee calculation
- Add detailed error types for metadata generation failures
- Implement metadata preview functionality for debugging

### Success Criteria:

**Automated Verification**
- [ ] CIP-68 metadata generation produces compliant output format
- [ ] Metadata size stays within Cardano transaction limits for test data
- [ ] JSON serialization works correctly for all metadata types
- [ ] Metadata validation functions correctly identify compliance issues

**Manual Verification**
- [ ] Generated metadata can be manually validated against CIP-68 specification
- [ ] IPFS hash integration produces valid content references
- [ ] API endpoints return properly formatted metadata in responses
- [ ] Metadata generation handles various chemical structure types correctly
- [ ] Error handling provides clear feedback for metadata generation issues

## Phase 4: Transaction Building Infrastructure

### Overview
Implement the core transaction building functionality that creates unsigned Cardano transactions with CIP-68 metadata for validated chemical reactions.

### Changes Required:

#### 1. Transaction Builder Core
**File**: `packages/plutus-validator/src/PlutusValidator/Transaction.hs`
**Changes**: Cardano transaction construction with metadata

**Implementation Requirements:**
- Implement transaction building using Cardano API libraries
- Create unsigned transaction construction with CIP-68 metadata attachment
- Add UTxO selection logic for single-UTxO strategy
- Implement transaction fee estimation for different metadata sizes
- Include change output calculation and management
- Add transaction serialization for wallet signing compatibility
- Handle transaction validation before returning to client

#### 2. Plutus Validator Scripts (Minimal)
**File**: `packages/plutus-validator/src/PlutusValidator/Validator.hs`
**Changes**: Minimal on-chain validation logic

**Implementation Requirements:**
- Implement basic Plutus validator for chemical transaction acceptance
- Focus on transaction format validation rather than chemical logic
- Include metadata presence and format checking on-chain
- Add basic UTxO validation to ensure transaction integrity
- Create validator compilation and script serialization functions
- Implement validator testing framework for on-chain behavior
- Keep validator logic minimal to reduce execution costs

#### 3. Preview Testnet Integration
**File**: `packages/plutus-validator/src/PlutusValidator/Cardano.hs`
**Changes**: Cardano testnet communication and query capabilities

**Implementation Requirements:**
- Implement Cardano node communication for Preview testnet
- Add transaction submission capabilities for testing
- Create query functions for existing on-chain chemical data
- Include network error handling and retry logic
- Add transaction status monitoring capabilities
- Implement UTxO querying for transaction building
- Handle testnet-specific configuration and magic numbers

### Success Criteria:

**Automated Verification**
- [ ] Transaction building produces valid unsigned transactions
- [ ] Plutus validator scripts compile and validate correctly
- [ ] Testnet communication works without network errors
- [ ] Transaction fee estimation provides accurate results
- [ ] All transaction building tests pass consistently

**Manual Verification**
- [ ] Built transactions can be signed and submitted to Preview testnet successfully
- [ ] CIP-68 metadata appears correctly in submitted transactions
- [ ] Validator scripts execute properly when transactions are processed
- [ ] Query functions retrieve existing transaction data accurately
- [ ] Integration with mol-adt service produces valid transaction workflows

## Phase 5: End-to-End Integration and Testing

### Overview
Complete the service integration with comprehensive testing and prepare for production-ready deployment in the ChimiaDAO ecosystem.

### Changes Required:

#### 1. Integration Testing Suite
**File**: `packages/plutus-validator/test/Test/Integration.hs`
**Changes**: Comprehensive end-to-end testing

**Implementation Requirements:**
- Create integration tests with running mol-adt service
- Implement full workflow testing from chemical data to blockchain transaction
- Add testnet integration tests with actual transaction submission
- Include performance testing for transaction building speed
- Test error scenarios and recovery mechanisms
- Add concurrent request testing for service reliability
- Implement automated regression testing for API compatibility

#### 2. API Documentation and Monitoring
**File**: `packages/plutus-validator/src/PlutusValidator/API.hs`
**Changes**: Enhanced API with documentation and monitoring

**Implementation Requirements:**
- Add Servant API documentation generation
- Implement request/response logging for debugging
- Include performance metrics collection for transaction building
- Add rate limiting for transaction building endpoints
- Create detailed error reporting with blockchain context
- Implement API versioning strategy for future compatibility
- Add service health metrics beyond basic health checks

#### 3. Production Readiness
**File**: `packages/plutus-validator/src/PlutusValidator/Config.hs`
**Changes**: Environment-based configuration and deployment support

**Implementation Requirements:**
- Add environment variable configuration support
- Create different configuration profiles (development, testing)
- Implement secure configuration loading for sensitive data
- Add logging configuration with appropriate levels
- Include service discovery configuration for production deployment
- Create configuration validation with helpful error messages
- Add configuration hot-reloading for operational flexibility

### Success Criteria:

**Automated Verification**
- [ ] `make -C packages/plutus-validator check` passes all tests and linting
- [ ] Integration tests with mol-adt service pass consistently
- [ ] Testnet integration tests complete full transaction workflows
- [ ] Performance tests meet requirements (<5 seconds for transaction building)
- [ ] No memory leaks or resource issues under load testing

**Manual Verification**
- [ ] Service works end-to-end when tested through Python backend integration
- [ ] Complete user workflow from chemical submission to blockchain verification works
- [ ] API documentation accurately reflects service capabilities
- [ ] Error handling provides helpful feedback for troubleshooting
- [ ] Service integrates smoothly with existing ChimiaDAO development environment

## Performance Considerations

### Transaction Building Optimization
- Minimize metadata size through efficient CIP-68 encoding
- Implement UTxO caching to reduce blockchain queries
- Use connection pooling for mol-adt service integration
- Optimize transaction fee calculations with caching

### Service Scalability
- Design stateless service architecture for horizontal scaling
- Implement request queuing for high-load scenarios
- Use connection pooling for Cardano node communication
- Plan for caching layer for frequently accessed blockchain data

## Migration Notes

Since this is a new service implementation:
- No data migration required
- Ensure API compatibility with planned Python backend integration
- Coordinate service startup order (mol-adt must be available)
- Plan for graceful service integration into existing development workflow

## References

* Original ticket: `specifications/1. plutus-validator/0. initial-setup/feature.md`
* Molecular ADT integration: `packages/mol-adt/src/MolADT/API.hs:24-41`
* Service architecture: `packages/mol-adt/mol-adt.cabal:1-115`
* API patterns: `packages/mol-adt/app/Main.hs:15-38`
* Testing framework: `packages/mol-adt/test/Spec.hs:16-27`
* Integration example: `packages/mol-adt/examples/test_api.py:16-84`
* Project documentation: `CLAUDE.md`