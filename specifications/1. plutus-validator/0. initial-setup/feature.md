---
date: 2025-10-02T17:47:08+08:00
researcher: Claude
git_commit: 6dfb852a2e6d1fc1c07fb4445cd3aa85c1c4766b
branch: main
repository: catalyst-usecase-concept
topic: "Plutus Validator Service Initial Setup Feature Specification"
tags: [feature, requirements, specification, plutus-validator, haskell, blockchain, cardano, on-chain, chemistry]
status: complete
last_updated: 2025-10-02
last_updated_by: Claude
type: feature
---

# Plutus Validator Service Initial Setup Feature

## Overview
Establish the foundational Plutus validator service that provides on-chain verification of chemical synthesis steps for the ChimiaDAO platform. This service complements the existing molecular ADT service by implementing blockchain-specific validation logic, transaction building, and CIP-68 metadata compliance for chemical data.

## Business Value

### For ChimiaDAO Platform
- **On-Chain Verification**: Immutable validation proofs for chemical reactions recorded on Cardano blockchain
- **Decentralized Trust**: Eliminates need for centralized authority in chemical data validation
- **Regulatory Compliance**: Blockchain audit trails for pharmaceutical and chemical research
- **Interoperability**: Standard CIP-68 metadata enables integration with other Cardano dApps

### For Chemists and Researchers
- **Tamper-Proof Records**: Immutable storage of validated chemical synthesis pathways
- **Global Verification**: Anyone can independently verify chemical reaction claims on-chain
- **Research Attribution**: Cryptographic proof of priority and ownership for chemical discoveries
- **Collaboration Incentives**: Token-based rewards for contributing validated chemical knowledge

## Important Context
This service integrates directly with the existing molecular ADT service (running on :3002) to consume validated molecular data and create on-chain verification transactions. It runs as a separate Haskell service on port 3001 and uses Plutus Framework for smart contract development.

### Current Implementation
No existing Plutus validator service - starting from scratch with integration points to the existing mol-adt service at `packages/mol-adt/`.

### Composition Pattern
- **Haskell Servant API**: RESTful HTTP service with type-safe routing for transaction building
- **Plutus Framework**: On-chain validators and off-chain transaction building code
- **Cardano Integration**: Direct communication with Cardano testnet for transaction submission
- **mol-adt Integration**: HTTP client calls to consume validated molecular data

### Data Model
- **Plutus Validator Scripts**: On-chain validation logic for chemical reactions
- **Transaction Builder**: Off-chain code for creating unsigned Cardano transactions
- **CIP-68 Metadata**: Standard metadata format for chemical data on Cardano
- **IPFS References**: On-chain storage of IPFS content hashes for detailed chemical data

## User Stories
(in given/when/then format)

### Chemist User
1. **Chemist**: **Given** I have submitted a valid reaction to the molecular ADT service, **when** I request on-chain verification, **then** the Plutus validator creates an unsigned transaction with CIP-68 metadata containing IPFS hash of my reaction data - Enables immutable storage of verified chemical reactions

2. **Chemist**: **Given** I want to verify an existing on-chain reaction, **when** I provide a transaction ID, **then** the Plutus validator retrieves and validates the on-chain metadata against current chemical rules - Provides independent verification of published chemical claims

### Python Backend Developer
1. **Backend Developer**: **Given** a reaction has been validated by mol-adt service, **when** I call the Plutus validator service, **then** it returns an unsigned transaction ready for wallet signing - Enables seamless integration between off-chain validation and on-chain storage

2. **Backend Developer**: **Given** I need to query existing on-chain reactions, **when** I call the validator query endpoints, **then** the service returns structured data about validated reactions with IPFS references - Supports building reaction browsers and search functionality

### Blockchain Developer
1. **Blockchain Developer**: **Given** I want to build applications using ChimiaDAO data, **when** I query the Cardano blockchain, **then** I can reliably parse CIP-68 compliant chemical metadata - Enables ecosystem development and third-party integrations

2. **Blockchain Developer**: **Given** I need to validate Plutus scripts, **when** I run the validator tests, **then** all chemical validation logic executes correctly on Cardano testnet - Ensures smart contract correctness and security

## Core Functionality

### On-Chain Validation Logic
- Plutus validator scripts that verify chemical reaction constraints on-chain
- Atom conservation validation ensuring balanced chemical equations
- Basic stoichiometry checks for reaction feasibility
- Integration with CIP-68 metadata standards for chemical data

### Transaction Building Service
- HTTP API endpoints for creating unsigned Cardano transactions
- CIP-68 metadata generation from mol-adt service data
- IPFS hash inclusion for linking to detailed chemical data
- Transaction fee estimation and UTxO management

### Blockchain Integration
- Direct communication with Cardano testnet nodes
- Query capabilities for existing on-chain chemical data
- Validation of existing transactions and metadata
- Support for multiple wallet types and signing workflows

### API Service Layer
- RESTful endpoints using Servant framework (consistent with mol-adt service)
- JSON request/response format for Python backend integration
- Health checks and service monitoring capabilities
- Error handling with detailed blockchain-specific error codes

## Requirements

### Functional Requirements
- **Plutus Validator Logic**: Implement basic on-chain validation for chemical reactions
- **Transaction Building**: Create unsigned transactions with CIP-68 metadata for chemical data
- **Metadata Compliance**: Generate CIP-68 compliant metadata from mol-adt service responses
- **IPFS Integration**: Include IPFS content hashes in on-chain metadata for detailed data storage
- **Blockchain Queries**: Query existing transactions and validate on-chain chemical metadata
- **mol-adt Integration**: HTTP client to consume validated molecular data from existing service
- **API Endpoints**: Servant-based HTTP API for transaction building and validation

### Non-Functional Requirements

#### Security & Permissions
- **Input Validation**: Sanitize all chemical data received from mol-adt service
- **Transaction Security**: Never handle private keys - only build unsigned transactions
- **Smart Contract Security**: Implement proper Plutus validator safety checks
- **API Security**: Rate limiting and authentication for transaction building endpoints

#### Blockchain Integration
- **Testnet Focus**: Initial implementation targets Cardano testnet (Preview/Preprod)
- **UTxO Management**: Efficient handling of UTxO selection and change outputs
- **Fee Estimation**: Accurate transaction fee calculation for different transaction sizes
- **Error Handling**: Proper handling of blockchain network errors and timeouts

## Design Considerations

### Plutus Validator Architecture
- Minimal on-chain validation logic focusing on essential chemical constraints
- Efficient script size to minimize execution costs on Cardano
- Clear separation between on-chain validators and off-chain transaction building
- Extensible design for future addition of more complex chemical validation rules

### CIP-68 Metadata Design
- Standardized chemical data format for interoperability
- Efficient encoding to minimize transaction size and fees
- Clear versioning strategy for metadata format evolution
- Integration with IPFS for detailed data storage while keeping on-chain data minimal

### Integration Patterns
- HTTP client integration with mol-adt service on :3002
- Consistent error handling and logging with existing services
- JSON API design matching mol-adt service patterns
- Clear separation of concerns between off-chain validation and on-chain storage

## Implementation Considerations

### Technical Architecture
- **Haskell Service**: Servant-based HTTP API server running on port 3001
- **Plutus Framework**: Use latest stable Plutus version for validator development
- **Cardano Integration**: cardano-api and cardano-cli integration for blockchain interaction
- **Development Environment**: Support local development with Cardano testnet

### Dependencies
- **Plutus Framework**: Core smart contract development platform
- **Cardano API Libraries**: cardano-api, cardano-cli-emulator, plutus-ledger
- **Servant Framework**: Consistent with mol-adt service API patterns
- **HTTP Client Libraries**: For integration with mol-adt service
- **CIP-68 Libraries**: Metadata standard implementation

### Testing Strategy
- **Unit Tests**: Plutus validator logic testing using Plutus testing framework
- **Integration Tests**: End-to-end testing with mol-adt service and Cardano testnet
- **Property Tests**: QuickCheck-based testing for chemical validation properties
- **Smart Contract Tests**: Plutus validator testing with realistic chemical data

## Success Criteria

### Core Functionality
- Plutus validator successfully validates basic chemical reactions on Cardano testnet
- Transaction building API creates valid unsigned transactions with CIP-68 metadata
- Integration with mol-adt service works seamlessly for realistic chemical workflows
- IPFS hash inclusion enables retrieval of detailed chemical data from on-chain metadata

### Technical Implementation
- Haskell project builds successfully with Cabal and integrates Plutus dependencies
- All validator tests pass consistently in development environment
- Service starts and responds to health checks on port 3001
- API endpoints integrate correctly with Python backend via HTTP/JSON

### Engagement Metrics
- Zero crashes or unhandled exceptions during normal operation
- Transaction building success rate >99% for validated chemical data
- API response time consistently <5 seconds for transaction building
- Smart contract validation accuracy matches mol-adt service validation results

### Business Impact
- Enables immutable storage of ChimiaDAO validated chemical reactions
- Provides foundation for decentralized chemical knowledge marketplace
- Demonstrates practical blockchain application for scientific research
- Creates pathway for tokenizing validated chemical contributions

## Scope Boundaries

### Definitely In Scope
- Basic Plutus validator for chemical reaction verification
- Transaction building API with CIP-68 metadata generation
- Integration with existing mol-adt service via HTTP client
- Cardano testnet deployment and testing
- Service API documentation and basic monitoring

### Definitely Out of Scope
- Mainnet deployment and production configuration
- Advanced chemical validation logic (handled by mol-adt service)
- Wallet integration and private key management
- Frontend user interface components
- Advanced tokenomics or reward mechanisms

### Future Considerations
- Mainnet deployment with production security review
- Advanced Plutus validators for complex multi-step reactions
- Integration with other Cardano DeFi protocols for chemical IP trading
- Cross-chain bridges for chemical data interoperability
- Advanced metadata standards for specialized chemical domains

## Open Questions & Risks

### Questions Needing Resolution
- **Plutus Version**: Which version of Plutus framework provides best stability/features balance?
- **CIP-68 Implementation**: Are there existing Haskell libraries for CIP-68 metadata generation?
- **Testnet Selection**: Should we target Preview testnet or Preprod testnet for development?
- **UTxO Strategy**: What's the optimal approach for UTxO management in chemical data transactions?

### Identified Risks
- **Plutus Complexity**: Development team learning curve for Plutus smart contract development
- **Cardano Integration**: Potential issues with testnet stability and API changes
- **Transaction Costs**: High fees might limit practical usage of on-chain chemical validation
- **Metadata Size Limits**: Cardano transaction size limits may constrain chemical metadata

## Next Steps
- Research latest Plutus framework version and development environment setup
- Design minimal viable Plutus validator for basic chemical reaction validation
- Implement HTTP client integration with existing mol-adt service
- Create transaction building API with CIP-68 metadata support
- Establish Cardano testnet integration and testing infrastructure
- Ready for integration testing with Python backend and frontend services