---
date: 2025-01-02T12:45:00-08:00
researcher: Claude
git_commit: a13458a7205ba4a56ac214f7e04afa9bfdda4c61
branch: main
repository: catalyst-usecase-concept
topic: "Molecular ADT Service Initial Setup Feature Specification"
tags: [feature, requirements, specification, molecular-adt, haskell, chemistry, type-safety]
status: complete
last_updated: 2025-01-02
last_updated_by: Claude
type: feature
---

# Molecular ADT Service Initial Setup Feature

## Overview
Establish the foundational Molecular ADT (Algebraic Data Type) service that provides type-safe molecular representation and validation for the ChimiaDAO on-chain verifiable chemistry platform. This service serves as the core molecular validation engine, converting between string notations (SMILES/SELFIES) and formal Haskell ADTs while ensuring chemical accuracy and type safety.

## Business Value

### For ChimiaDAO Platform
- **Type Safety**: Compile-time guarantees for molecular structure validity, preventing runtime errors in chemical data processing
- **Scientific Accuracy**: Formal mathematical representation of molecules reduces errors in chemical validation
- **Scalability**: Type-safe foundation enables confident extension of chemical validation capabilities
- **Regulatory Compliance**: Formal verification methods provide audit trails for chemical data validation

### For Chemists and Researchers
- **Reliable Validation**: Real-time feedback on molecular structure validity during drawing/input
- **Error Prevention**: Catches invalid chemical structures before blockchain submission
- **Property Calculation**: Immediate access to computed molecular properties (MW, LogP, TPSA)
- **Research Reproducibility**: Consistent molecular representation across the platform

## Important Context
This service is built using Haskell and leverages the molecular representation concepts from arXiv:2501.13633 "Representation of Molecules via Algebraic Data Types". It integrates with the mol-rep-haskell-bayes library for probabilistic molecular modeling.

### Current Implementation
Starting from scratch - no existing molecular ADT service implementation exists yet.

### Composition Pattern
- **Haskell Servant API**: RESTful HTTP service with type-safe routing
- **Cabal Build System**: Standard Haskell package management and building
- **Concurrent Request Handling**: Support for multiple simultaneous molecular validations
- **JSON API Integration**: Seamless integration with Python backend and Next.js frontend

### Data Model
- **Molecule ADT**: Haskell algebraic data types representing molecular structures
- **Atom Types**: Formal representation of chemical elements and bonding
- **Bond Types**: Single, double, triple, aromatic bond representations
- **Property Types**: Computed molecular properties (molecular weight, descriptors)

## User Stories
(in given/when/then format)

### Frontend Developer
1. **Frontend Developer**: **Given** a user has drawn a molecule in ChemDoodle, **when** the frontend sends SMILES notation to the mol-adt service, **then** the service returns validation status and ADT representation within 200ms - Enables real-time molecular validation during drawing

2. **Frontend Developer**: **Given** a user submits an invalid molecular structure, **when** the mol-adt service processes it, **then** the service returns specific validation errors with atom-level precision - Provides actionable feedback for structure correction

### Python Backend Developer
1. **Backend Developer**: **Given** a batch of reactions needs validation, **when** the Python API calls the mol-adt service for each molecule, **then** the service handles concurrent requests and returns consistent validation results - Supports efficient batch processing workflows

2. **Backend Developer**: **Given** a reaction analysis is requested, **when** the mol-adt service analyzes stoichiometry, **then** the service returns balanced equation status and mechanism hints - Enables comprehensive reaction validation

### Chemist User
1. **Chemist**: **Given** I've drawn a complex organic molecule, **when** the system validates my structure, **then** I receive immediate feedback on bond valences and structural stability - Prevents submission of chemically impossible structures

2. **Chemist**: **Given** I want to understand molecular properties, **when** I complete drawing a molecule, **then** the system displays calculated properties like molecular weight and LogP - Provides immediate chemical insights

## Core Functionality

### Molecular Structure Validation
- Convert SMILES/SELFIES strings to Haskell ADTs
- Validate atomic valences and bond configurations
- Check structural stability and chemical feasibility
- Provide atom-level error reporting for invalid structures

### Chemical Property Calculation
- Molecular weight computation
- LogP (lipophilicity) estimation
- TPSA (topological polar surface area) calculation
- Basic toxicity predictions using QSAR models

### Reaction Analysis
- Stoichiometry validation and equation balancing
- Atom conservation checks
- Reaction mechanism hint generation
- Feasibility assessment based on thermodynamics

### API Service
- RESTful HTTP endpoints using Servant framework
- JSON request/response format for frontend integration
- Concurrent request handling for batch operations
- Comprehensive error reporting and logging

## Requirements

### Functional Requirements
- **SMILES Parsing**: Parse standard SMILES notation into Haskell ADT representation
- **SELFIES Support**: Handle SELFIES (SELF-referencIng Embedded Strings) molecular representation
- **Valence Validation**: Verify all atoms meet chemical valence requirements
- **Bond Validation**: Ensure bond types and configurations are chemically valid
- **Property Calculation**: Compute standard molecular descriptors and properties
- **Reaction Balancing**: Validate stoichiometric balance in chemical equations
- **Error Reporting**: Provide detailed, actionable error messages for validation failures
- **API Documentation**: Auto-generated API documentation using Servant

#### Security & Permissions
- **Input Sanitization**: Validate and sanitize all chemical string inputs
- **Resource Limits**: Prevent resource exhaustion from malformed inputs
- **API Rate Limiting**: Implement basic rate limiting for abuse prevention
- **Error Information**: Avoid leaking system internals in error messages



## Design Considerations

### API Design
- RESTful endpoints following conventional HTTP methods
- JSON request/response format for broad client compatibility
- Versioned API paths for future extensibility
- Comprehensive error status codes

### Type Safety Architecture
- Leverage Haskell's type system for compile-time molecular validation
- ADT design that makes invalid molecular states unrepresentable
- Type-safe serialization/deserialization between JSON and ADTs
- Formal verification properties where applicable

### Chemical Accuracy
- Integration with established chemical libraries (mol-rep-haskell-bayes)
- Validation against known chemical databases
- Support for common organic chemistry functional groups
- Extensible framework for adding new chemical validation rules

## Implementation Considerations

### Technical Architecture
- **Haskell Service**: Servant-based HTTP API server
- **Cabal Project**: Standard Haskell build configuration
- **Library Dependencies**: mol-rep-haskell-bayes, servant, aeson for JSON
- **Port Configuration**: Service runs on port 3002
- **Development Environment**: Supports local development without Docker initially

### Dependencies
- **mol-rep-haskell-bayes**: Core molecular representation library
- **Haskell Platform**: GHC compiler and standard libraries
- **Servant**: Type-safe web API framework
- **Aeson**: JSON serialization/deserialization
- **Cabal**: Build system and package management

### Testing Strategy
- **Unit Tests**: Individual function testing using Tasty framework
- **Property Tests**: QuickCheck-based property testing for ADT invariants
- **Integration Tests**: End-to-end API testing with real chemical data
- **Performance Tests**: Benchmarking for response time requirements

## Success Criteria

### Core Functionality
- Service successfully validates common organic molecules (alkanes, aromatics, functional groups)
- SMILES/SELFIES conversion works bidirectionally without data loss
- Molecular properties calculated match reference chemical databases
- API responds within performance requirements under normal load

### Technical Implementation
- Haskell project builds successfully with Cabal
- All tests pass consistently in development environment
- Service starts and responds to health checks
- Integration with Python backend API works correctly

### Engagement Metrics
- Zero crashes or unhandled exceptions during normal operation
- Validation accuracy >95% for standard organic molecules
- API response time consistently <200ms for individual requests
- Successful processing of batch requests up to 100 molecules

### Business Impact
- Enables frontend real-time molecular validation
- Supports Python backend batch processing workflows
- Provides foundation for Plutus validator integration
- Demonstrates type-safe approach to chemical data validation

## Scope Boundaries

### Definitely In Scope
- Basic molecular ADT representation and validation
- SMILES parsing and property calculation
- HTTP API with JSON endpoints
- Unit and integration testing
- Documentation and API specification
- Local development setup (no Docker required initially)

### Definitely Out of Scope
- Advanced 3D molecular modeling or visualization
- Integration with external chemical databases
- Machine learning-based property prediction
- Docker containerization and deployment configuration
- Frontend client code (handled by Next.js service)

### Future Considerations
- Integration with larger chemical databases (PubChem, ChEMBL)
- Advanced reaction mechanism prediction
- 3D molecular conformation generation
- Machine learning models for property prediction
- Performance optimization for very large molecules

## Open Questions & Risks

### Questions Needing Resolution
- **Library Licensing**: Ensure mol-rep-haskell-bayes licensing is compatible with Apache 2.0
- **Chemical Accuracy**: Validation approach for edge cases and unusual molecular structures
- **API Versioning**: Strategy for handling breaking changes in molecular representation
- **Error Granularity**: Level of detail needed in validation error messages

### Identified Risks
- **Haskell Learning Curve**: Development team familiarity with Haskell and Servant
- **Chemical Domain Knowledge**: Ensuring validation rules match real chemistry requirements
- **Performance Scaling**: Memory usage with very large or complex molecular structures
- **Library Dependencies**: Availability and maintenance of mol-rep-haskell-bayes

## Next Steps
- Set up Cabal project structure with proper dependencies
- Implement basic SMILES parsing and ADT conversion
- Create core API endpoints for molecular validation
- Establish testing framework and initial test cases
- Document API specification and molecular ADT design
- Ready for integration testing with Python backend