---
date: 2025-10-04T15:49:08+08:00
researcher: Claude
git_commit: b8cf787333b75055d5dd46fbd2c9395dd4b245a1
branch: main
repository: catalyst-usecase-concept
topic: "Cardano Testnet Integration Feature Specification"
tags: [feature, requirements, specification, cardano, testnet, blockchain, credentials, configuration]
status: complete
last_updated: 2025-10-04
last_updated_by: Claude
type: feature
---

# Cardano Testnet Integration Feature

## Overview
Enhance the plutus-validator service (:3001) with comprehensive Cardano testnet integration, focusing on testnet credential creation, environment-based configuration, and developer setup documentation. This feature enables developers to seamlessly connect to Cardano testnets for testing ChimiaDAO's on-chain verifiable chemistry infrastructure.

## Business Value

### For ChimiaDAO Customers
- Enables testing of chemical reaction validation on Cardano blockchain without mainnet costs
- Provides a safe environment for validating chemistry data before mainnet deployment
- Reduces development risk through comprehensive testnet validation
- Allows integration testing with real blockchain infrastructure

### For End-Users
- Developers can test wallet integration and transaction building locally
- Chemistry researchers can validate reactions on testnet before committing to mainnet
- Provides familiar testnet workflow for blockchain developers joining the project
- Enables rapid prototyping and iteration of chemical validation workflows

## Important Context
Note: all paths provided in this document are relative to `packages/plutus-validator`, the plutus-validator package in this monorepo.
Exceptions:
* Any paths beginning with `specification/` are at the top level of the repository and NOT under `packages/`; the `specification/` directory is at the SAME LEVEL as the `packages/` directory.

### Current Implementation
The plutus-validator service currently has basic testnet integration:
- **Cardano.hs**: Contains Blockfrost API integration with hardcoded Preview testnet configuration
- **Config.hs**: Has `defaultPreviewConfig` and `preprodTestnetConfig` but limited environment variable support
- **README.md**: Lists Cardano testnet integration as "Phase 4: =Ë Planned"
- **Types.hs**: Defines transaction and metadata types compatible with Cardano

### Composition Pattern
The service follows Haskell + Servant architecture with:
- HTTP/JSON API endpoints for transaction building and querying
- Configuration loaded via environment variables and config files
- Integration with external services via HTTP clients (mol-adt service, Blockfrost API)

### Data Model
Key types defined in `src/PlutusValidator/Types.hs`:
- `TransactionRequest` and `TransactionResponse` for transaction building
- `CIP68Metadata` for chemical data metadata
- `CardanoNodeConfig` in `src/PlutusValidator/Cardano.hs` for testnet connection

## User Stories
(in given/when/then format)

### Blockchain Developer
1. **New Developer**: **Given** I'm setting up ChimiaDAO development environment, **when** I follow the testnet setup guide, **then** I can successfully create testnet credentials and connect to Cardano Preview testnet - Must include step-by-step instructions for generating payment keys, creating testnet addresses, and obtaining test ADA from faucets

2. **Developer**: **Given** I have testnet credentials, **when** I configure environment variables for my local development, **then** the plutus-validator service connects to my chosen testnet (Preview/Preprod) and can build transactions - Environment variables must override default configuration

3. **Integration Developer**: **Given** I'm integrating with the plutus-validator service, **when** I make API calls to build transactions, **then** the service uses my configured testnet environment and returns properly formatted unsigned transactions - Must validate network magic numbers and testnet addresses

### Chemistry Researcher
1. **Researcher**: **Given** I have validated chemical data from mol-adt service, **when** I submit it for blockchain validation on testnet, **then** I receive a transaction that can be signed with my testnet wallet - Must handle CIP-68 metadata for chemical data

2. **QA Tester**: **Given** I'm testing the full chemistry validation workflow, **when** I use the testnet environment, **then** I can complete the entire flow from molecule drawing to blockchain confirmation without mainnet costs - Must provide realistic testnet transaction costs

## Core Functionality

### Testnet Credential Creation & Wallet Setup
- **Cardano CLI Integration**: Support for generating payment key pairs (.vkey/.skey files)
- **Address Generation**: Create testnet addresses with appropriate network magic numbers (Preview=2, Preprod=1)
- **Wallet File Management**: Organize and secure credential files in development environment
- **Faucet Integration**: Instructions and automation for obtaining test ADA from official Cardano faucets

### Environment-Based Configuration
- **Network Selection**: Choose between Preview, Preprod, or custom testnet via environment variables
- **Blockfrost API Configuration**: Environment-specific project IDs and endpoints
- **Credential Path Management**: Configurable paths to wallet files and keys
- **Service URL Configuration**: Dynamic configuration of mol-adt service and other dependencies

### Developer Setup Documentation
- **Step-by-step Setup Guide**: Complete walkthrough from zero to working testnet integration
- **Environment Configuration Examples**: Sample .env files and configuration templates
- **Troubleshooting Guide**: Common issues and solutions for testnet connectivity
- **API Usage Examples**: Code samples for transaction building and querying

## Requirements

### Functional Requirements
- Service must support both Cardano Preview and Preprod testnets
- Environment variables must override default configuration settings
- Testnet credential generation must follow Cardano CLI standards
- Transaction building must validate network magic numbers to prevent mainnet accidents
- API endpoints must return testnet-appropriate transaction formats and fees
- Service must verify testnet connectivity on startup and provide health checks

### Non-Functional Requirements

#### Performance
- Testnet transaction building must complete within 30 seconds for standard chemical validation
- Service startup must validate testnet connectivity within 10 seconds

#### Security & Permissions
- Private keys must never be transmitted over API endpoints
- Service must validate testnet vs mainnet to prevent accidental mainnet transactions
- Environment variables containing API keys must be properly secured
- Testnet addresses must be validated before transaction building

#### User Experience
- Error messages must clearly distinguish between testnet configuration issues and chemical validation errors
- Setup documentation must enable new developers to achieve working testnet integration in under 30 minutes
- Configuration errors must provide actionable guidance for resolution

#### Mobile Support
- API responses must be compatible with mobile wallet integration (CIP-30 standard)
- Transaction formats must work with major Cardano testnet wallets (Nami, Eternl, Yoroi)

## Design Considerations

### Layout & UI
- Configuration validation UI in health check endpoint showing testnet connectivity status
- Clear API response format distinguishing between testnet and mainnet transaction data
- Environment configuration validation with helpful error messaging

### Responsive Behavior
- Graceful handling of testnet network outages with proper retry mechanisms
- Adaptive configuration loading based on environment variables and config files
- Clear fallback behavior when testnet services are unavailable

### State Management
- Configuration state must be loaded on service startup and refreshed when environment changes
- Testnet connectivity status must be monitored and exposed via health checks
- Transaction state must include testnet-specific validation and constraints

## Implementation Considerations

### Technical Architecture
- Extend existing `PlutusValidator.Config` module with comprehensive environment variable support
- Enhance `PlutusValidator.Cardano` module with multi-testnet configuration capabilities
- Add credential management utilities for key generation and address creation
- Integrate Cardano CLI commands for local development setup

### Dependencies
- Cardano CLI for credential generation (external system dependency)
- Enhanced Blockfrost API client configuration for multiple testnets
- Environment variable parsing libraries (already available in Haskell ecosystem)
- File system access for credential management

## Success Criteria

### Core Functionality
- Developers can complete testnet setup from documentation in under 30 minutes
- Service successfully connects to both Preview and Preprod testnets via configuration
- Transaction building works end-to-end with testnet wallets
- Chemical reaction validation completes successfully on testnet

### Technical Implementation
- Environment variables properly override all default configuration settings
- Testnet credential generation follows Cardano security best practices
- API responses include appropriate testnet network identifiers
- Health checks validate both service and testnet connectivity

### Engagement Metrics
- Developer setup success rate (target: >90% complete setup without support)
- Average time to first successful testnet transaction (target: <1 hour)
- Testnet transaction error rate (target: <5% for properly configured environments)

### Business Impact
- Reduced development friction for blockchain integration
- Increased confidence in mainnet deployment through comprehensive testnet validation
- Faster onboarding of new developers to ChimiaDAO blockchain components

## Scope Boundaries

### Definitely In Scope
- Testnet credential creation automation and documentation
- Environment-based configuration for Preview and Preprod testnets
- Comprehensive developer setup documentation with examples
- Blockfrost API integration for testnet environments
- Transaction building and validation on testnets
- Health checks for testnet connectivity

### Definitely Out of Scope
- Mainnet configuration or deployment procedures
- Wallet software development or custom wallet creation
- Cardano node operation or infrastructure management
- Smart contract deployment automation
- Production monitoring and alerting systems

### Future Considerations
- Integration with hardware wallet testing workflows
- Automated testnet environment provisioning
- Advanced transaction monitoring and analytics
- Custom testnet configuration for development teams

## Open Questions & Risks

### Questions Needing Resolution
- Should we support Guild Network testnet in addition to Preview/Preprod?
- What level of automation should we provide for faucet funding vs manual process?
- Should credential generation be integrated into the service or remain CLI-based?
- How should we handle testnet network upgrades and hard fork coordination?

### Identified Risks
- Testnet availability and stability affecting development workflows
- Blockfrost API rate limiting impacting development experience
- Credential security in development environments
- Configuration complexity overwhelming new developers
- Testnet vs mainnet configuration mistakes

## Next Steps
- Enhance `PlutusValidator.Config` module with environment variable support
- Create comprehensive testnet setup documentation
- Add credential generation utilities and validation
- Implement multi-testnet configuration capabilities
- Create example configurations and troubleshooting guides
- Ready for implementation planning