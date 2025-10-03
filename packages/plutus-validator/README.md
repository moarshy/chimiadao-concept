# Plutus Validator Service

Haskell-based transaction building service that creates unsigned Cardano transactions with CIP-68 metadata for validated chemical reactions. This service integrates with the mol-adt service to provide blockchain verification capabilities for ChimiaDAO's on-chain verifiable chemistry platform.

## Overview

The Plutus Validator Service acts as a blockchain bridge, consuming validated chemical data from the mol-adt service and creating unsigned Cardano transactions ready for wallet signing. It implements CIP-68 metadata standards for chemical data interoperability.

## Architecture

- **Port**: 3001 (complementing mol-adt service on 3002)
- **Target**: Cardano Preview Testnet
- **Integration**: HTTP/JSON API with mol-adt service
- **Framework**: Haskell + Servant + Plutus

## API Endpoints

### Health Check
- `GET /health` - Service status and dependency health

### Transaction Building
- `POST /transaction/build` - Build unsigned transaction with CIP-68 metadata
- `POST /transaction/query` - Query existing transaction validation status
- `GET /transaction/{id}` - Get transaction details by ID

### Metadata Validation
- `POST /metadata/validate` - Validate CIP-68 metadata compliance

## Development

### Build
```bash
cabal build
```

### Test
```bash
cabal test
```

### Run
```bash
cabal run plutus-validator-service
```

## Implementation Status

**Phase 1: ✅ Complete**
- Basic project structure and configuration
- API types and Servant endpoints
- Health check functionality
- Test framework setup

**Phase 2: 🚧 Pending**
- HTTP API service implementation
- mol-adt client integration
- CORS and error handling

**Phase 3: 📋 Planned**
- CIP-68 metadata generation
- IPFS hash integration
- Metadata validation

**Phase 4: 📋 Planned**
- Plutus validator scripts
- Transaction building logic
- Cardano testnet integration

**Phase 5: 📋 Planned**
- End-to-end integration testing
- Production readiness features
- Performance optimization

## Dependencies

- Plutus framework for smart contract development
- Cardano API libraries for blockchain integration
- Servant for type-safe HTTP APIs
- Aeson for JSON serialization
- HTTP client for mol-adt integration

## License

Apache 2.0