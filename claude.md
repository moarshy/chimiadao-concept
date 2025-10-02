# ChimiaDAO: On-Chain Verifiable Chemistry - Development Environment

**Project**: Cardano Catalyst ₳100k Proposal for On-Chain Verifiable Chemistry Infrastructure

ChimiaDAO is building the first **on-chain verifiable chemistry infrastructure** on Cardano, enabling transparent, reproducible chemical synthesis validation through blockchain technology. This project addresses the $5T chemistry industry's reliance on centralized, opaque data systems by creating a decentralized science (DeSci) platform with type-safe molecular representation using Haskell ADTs and Plutus smart contracts.

## Architecture Overview

Microservices architecture combining:
- **Type-safe molecular representation** using Haskell Algebraic Data Types (inspired by arxiv:2501.13633)
- **Plutus smart contracts** for on-chain synthesis verification (:3001)
- **Molecular ADT Service** in Haskell for type-safe chemistry (:3002)
- **Python/FastAPI backend** for main application logic (:8000)
- **Next.js frontend** with chemical drawing tools (:3000)
- **IPFS storage** for decentralized chemical data (:5001)
- **PostgreSQL** for relational data (:5432)

## Project Structure

- **Haskell Services**: Plutus validators (:3001) and Molecular ADT service (:3002)
- **Python Backend**: FastAPI with UV package manager (:8000)
- **Frontend**: Next.js with Bun package manager (:3000)
- **Storage**: IPFS (:5001) + PostgreSQL (:5432)
- **Blockchain**: Cardano Testnet integration

## Development Commands

### Haskell Services (Plutus Validators + Molecular ADT)
```bash
# Install dependencies
cabal update && cabal build

# Start Plutus validator service (:3001)
cabal run plutus-validator-service

# Start Molecular ADT service (:3002)
cabal run mol-adt-service

# Run tests
cabal test
```

### Python Backend (FastAPI - :8000)
```bash
# Install dependencies
uv sync

# Start development server
uv run fastapi dev
```

### Frontend (Next.js - :3000)
```bash
# Install dependencies
bun install

# Start development server
bun dev

```

### Full Stack Development
```bash
# Start all services with Docker Compose
docker compose up -d

# View logs
docker compose logs -f

# Stop all services
docker compose down
```

## Key Technologies & Package Managers

- **Haskell**: Cabal for Plutus validators and molecular ADT services
- **Python**: UV for FastAPI backend and database operations
- **TypeScript/React**: Bun for Next.js frontend development
- **Blockchain**: Plutus (Haskell) for Cardano smart contracts
- **Storage**: IPFS for decentralized data, PostgreSQL for relational data
- **Chemistry**: ChemDoodle/Ketcher for molecular drawing, SMILES/SELFIES notation

## Core Features

### Chemical Validation Pipeline
1. **Molecular Drawing**: Web-based chemical structure editor
2. **SMILES Conversion**: String notation to Haskell ADT conversion
3. **Type Safety**: Compile-time validation of molecular structures
4. **Reaction Analysis**: Stoichiometry and feasibility checking
5. **Blockchain Verification**: On-chain Plutus validator execution
6. **IPFS Storage**: Decentralized storage with content addressing
7. **Dashboard**: User interface for reaction management

## Development Workflow

### User Journey - Chemical Reaction Submission
1. **Connect Wallet**: Link Cardano wallet to ChimiaDAO
2. **Draw Molecule**: Use chemical drawing tool to create molecular structure
3. **Submit Reaction**: Define reactants, products, and conditions
4. **ADT Validation**: System validates using type-safe molecular representation
5. **On-Chain Verification**: Plutus validator confirms reaction validity
6. **IPFS Storage**: Reaction data stored on IPFS with hash recorded on-chain
7. **View Results**: Dashboard shows validation outcome and transaction details

### Service Integration Flow
- **Next.js Frontend** (:3000) ↔ **Python API** (:8000) ↔ **Mol-ADT Service** (:3002)
- **Python API** ↔ **Plutus Validators** (:3001) ↔ **Cardano Testnet**
- **Python API** ↔ **IPFS** (:5001) + **PostgreSQL** (:5432)

## Important References

- **Academic Foundation**: arXiv:2501.13633 - "Representation of Molecules via Algebraic Data Types"
- **Implementation Library**: [Mol-Rep-Haskell-Bayes](https://github.com/oliverjgoldstein/Mol-Rep-Haskell-Bayes)
- **Open Reaction Database**: [ORD Schema](https://github.com/open-reaction-database/ord-schema)
- **License**: Apache 2.0 for all components

## Package Manager Standards

- **Haskell**: Use Cabal for all Plutus and molecular ADT services
- **Python**: Use UV for FastAPI backend and all Python dependencies
- **JavaScript/TypeScript**: Use Bun for Next.js frontend and all Node.js operations