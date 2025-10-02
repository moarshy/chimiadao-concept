# ChimiaDAO: On-Chain Verifiable Chemistry - Product Requirements Document

**Version**: 1.0
**Date**: 2025-09-29
**Status**: Draft
**Project**: Cardano Catalyst ₳100k Proposal

## Executive Summary

ChimiaDAO is building the first **on-chain verifiable chemistry infrastructure** on Cardano, enabling transparent, reproducible chemical synthesis validation through blockchain technology. This MVP establishes the foundational infrastructure for decentralized science (DeSci) on Cardano.

## Problem Statement

- **$5T chemistry industry** relies on centralized, opaque data systems
- **SMILES/SELFIES representations** are error-prone and lack formal verification
- **Synthesis knowledge is siloed**, slowing scientific collaboration and reproducibility
- **No blockchain infrastructure** exists for verifiable chemical data

## Solution Overview

A microservices architecture combining:
- **Type-safe molecular representation** using Haskell ADTs
- **Plutus smart contracts** for on-chain synthesis verification
- **Python/TypeScript stack** for rapid development and familiar tooling
- **IPFS storage** for decentralized chemical data
- **Next.js frontend** for intuitive user experience

## Architecture

### Microservices Design
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Next.js       │    │   Python API     │    │   Plutus        │
│   Frontend      │◄──►│   (FastAPI)      │◄──►│   Validators    │
│   :3000         │    │   :8000          │    │   :3001         │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │                          │
                              ▼                          ▼
                    ┌──────────────────┐    ┌─────────────────┐
                    │   Mol-ADT        │    │   Cardano       │
                    │   Service        │    │   Testnet       │
                    │   :3002          │    │                 │
                    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌──────────────────┐    ┌─────────────────┐
                    │   IPFS           │    │   PostgreSQL    │
                    │   :5001          │    │   :5432         │
                    └──────────────────┘    └─────────────────┘
```

## Core Components

### 1. Plutus Validator Service (:3001)
**Technology**: Haskell, Plutus Framework
**Responsibility**: On-chain validation of chemical synthesis steps

**Features**:
- Validate reaction stoichiometry
- Verify molecular transformations
- CIP-68 metadata compliance
- Transaction building utilities

**API Endpoints**:
```
POST /validate-reaction
POST /build-transaction
GET /validator-hash
```

### 2. Molecular ADT Service (:3002)
**Technology**: Haskell, Servant, mol-rep-haskell-bayes
**Responsibility**: Type-safe molecular representation and validation

**Features**:
- SMILES/SELFIES to ADT conversion
- Molecular structure validation
- Chemical property calculation
- Reaction pathway analysis

**API Endpoints**:
```
POST /validate-molecule
POST /convert-smiles
POST /analyze-reaction
GET /molecule-properties
```

### 3. Python Backend API (:8000)
**Technology**: FastAPI, SQLAlchemy, Pydantic
**Responsibility**: Main application logic and data orchestration

**Features**:
- User authentication & authorization
- Reaction submission workflow
- Data persistence (PostgreSQL + IPFS)
- Integration with Haskell services
- RESTful API for frontend

**API Endpoints**:
```
POST /auth/login
POST /reactions/submit
GET /reactions/{id}
GET /user/dashboard
POST /molecules/upload
```

### 4. Next.js Frontend (:3000)
**Technology**: React, TypeScript, Next.js, TailwindCSS
**Responsibility**: User interface and experience

**Features**:
- Molecular structure drawing (ChemDoodle/Ketcher)
- Reaction submission forms
- Validation result visualization
- User dashboard
- Cardano wallet integration

### 5. IPFS Storage (:5001)
**Technology**: IPFS Kubo
**Responsibility**: Decentralized chemical data storage

**Features**:
- Store molecular structures
- Reaction pathway data
- Scientific literature references
- Content addressing for integrity

### 6. PostgreSQL Database (:5432)
**Responsibility**: Relational data storage

**Schema**:
- Users, reactions, molecules
- Validation results
- IPFS content hashes
- Transaction references

## User Stories

### Chemist User Journey
1. **Connect Wallet**: Link Cardano wallet to ChimiaDAO
2. **Draw Molecule**: Use chemical drawing tool to create molecular structure
3. **Submit Reaction**: Define reactants, products, and conditions
4. **ADT Validation**: System validates using type-safe molecular representation
5. **On-Chain Verification**: Plutus validator confirms reaction validity
6. **IPFS Storage**: Reaction data stored on IPFS with hash recorded on-chain
7. **View Results**: Dashboard shows validation outcome and transaction details

### Researcher User Journey
1. **Browse Reactions**: Search validated chemical transformations
2. **Verify Claims**: Check on-chain validation proofs
3. **Access Data**: Download molecular data from IPFS
4. **Collaborate**: Comment and build upon existing reactions

## Technical Requirements

### MVP Scope (6 months, ₳100k budget)
- [ ] **≥50 reactions** across ≥3 common reaction classes
- [ ] **≥1 complete retrosynthesis pathway**
- [ ] **Basic Plutus validator** for reaction step verification
- [ ] **Demo UI** with molecular drawing and submission
- [ ] **≥5 external testers** from Chemistry/Physics labs

### Performance Requirements
- **Response time**: <2s for molecular validation
- **Throughput**: Handle 100 concurrent users
- **Availability**: 99% uptime for testnet deployment
- **Storage**: Efficient IPFS pinning strategy

### Security Requirements
- **Input validation**: All chemical data sanitized
- **Wallet security**: Non-custodial Cardano integration
- **API security**: Rate limiting and authentication
- **Smart contract audits**: Plutus validator security review

## Development Stack

### Languages & Frameworks
- **Frontend**: TypeScript, React, Next.js
- **Backend**: Python (FastAPI), Haskell (Servant)
- **Blockchain**: Haskell (Plutus), Aiken (alternative)
- **Database**: PostgreSQL, IPFS

### Development Tools
- **Containerization**: Docker, Docker Compose
- **Testing**: Jest (frontend), Pytest (Python), Tasty (Haskell)
- **CI/CD**: GitHub Actions
- **Monitoring**: Prometheus, Grafana

## Deployment Strategy

### Docker Compose Setup
```yaml
services:
  plutus-validator-service:
    build: ./plutus-validators
    ports: ["3001:3001"]

  mol-adt-service:
    build: ./haskell-mol-adt
    ports: ["3002:3002"]

  python-api:
    build: ./python-backend
    ports: ["8000:8000"]
    depends_on: [plutus-validator-service, mol-adt-service]

  nextjs-frontend:
    build: ./frontend
    ports: ["3000:3000"]

  ipfs:
    image: ipfs/kubo
    ports: ["4001:4001", "5001:5001", "8080:8080"]

  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: chimiadao
```

### Environment Setup
- **Development**: Local Docker Compose
- **Testing**: Cardano Testnet (Preview/Preprod)
- **Production**: Cloud deployment with redundancy

## Success Metrics

### Technical Metrics
- **Reaction validation accuracy**: >95%
- **Type safety coverage**: 100% for molecular ADTs
- **Smart contract test coverage**: >90%
- **API response time**: <2 seconds average

### Adoption Metrics
- **Active users**: 50+ during pilot phase
- **Validated reactions**: 50+ unique chemical transformations
- **External testers**: 5+ academic/industry labs
- **Community engagement**: GitHub stars, Discord members

### Business Metrics
- **Catalyst funding**: ₳100k secured and deployed
- **Partnership pipeline**: 3+ academic collaborations
- **Future funding**: Next round preparation (₳500k+)

## Risks & Mitigations

### Technical Risks
- **Haskell learning curve**: Use minimal Haskell services, focus on Python/TS
- **Plutus complexity**: Start with simple validators, iterate
- **Integration challenges**: Robust API contracts and testing

### Market Risks
- **DeSci adoption**: Focus on real chemist pain points
- **Cardano ecosystem**: Build bridges to other chains if needed
- **Regulatory**: Apache 2.0 license, academic focus

## Timeline & Milestones

### Month 1-2: Foundation
- [ ] Docker Compose setup
- [ ] Basic Haskell services (ADT + Plutus)
- [ ] Python API scaffolding
- [ ] Database schema design

### Month 3-4: Core Features
- [ ] Molecular drawing integration
- [ ] Reaction validation pipeline
- [ ] IPFS storage implementation
- [ ] Basic frontend UI

### Month 5-6: Testing & Launch
- [ ] External tester onboarding
- [ ] Security audit
- [ ] Documentation completion
- [ ] Community demo and feedback

## License & Open Source

- **Code**: Apache 2.0 license for all components
- **Data**: Open access with on-chain provenance
- **Documentation**: CC-BY for educational materials
- **Community**: GitHub Discussions, Discord server