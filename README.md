# ChimiaDAO: On-Chain Verifiable Chemistry

## Project Catalyst (Use Cases: Concept)
We're submitting **On-Chain Verifiable Chemistry** (₳100k) as a proto-infrastructure MVP for Cardano:

- **Type-safe Haskell molecular representation** — inspired by O. J. Goldstein's work on the limitations of SMILES/SELFIES → https://github.com/oliverjgoldstein
- **Plutus validators for (retro)synthesis step verification** — WIP; ETHGlobal SF demo here → https://ethglobal.com/showcase/chimiadao-xsmjg
- **Demo UI + docs** — WIP; if you're aligned and transparent, we'd love to collaborate.

👉 **Full proposal & docs:** https://chimiadao.github.io/catalyst-usecase-concept/

## Quick Start

```bash
# Start all services for development
make dev

# Check service health
make health

# Stop all services
make down
```

## Development Setup

### Prerequisites
- Docker & Docker Compose
- Make (optional, but recommended)

### Architecture
- **Plutus Validators** (:3001) - On-chain synthesis verification
- **Molecular ADT Service** (:3002) - Type-safe chemistry in Haskell
- **FastAPI Backend** (:8000) - Main application logic
- **Next.js Frontend** (:3000) - Chemical drawing tools
- **IPFS** (:5001) - Decentralized storage
- **PostgreSQL** (:5432) - Relational data

### Docker Compose Layering

We use **two compose files** for flexible deployment:

```bash
# Development (with hot-reloading, exposed ports, dev tools)
docker compose -f docker-compose.yml -f docker-compose.dev.yml up

# Production (base configuration only)
docker compose up
```

**File Structure:**
- `docker-compose.yml` - Base configuration for all environments
- `docker-compose.dev.yml` - Development overrides (volume mounts, debug ports, etc.)

### Makefile Commands

The Makefile provides convenient shortcuts for common development tasks:

#### Essential Commands
```bash
make dev          # Start all services in development mode
make down         # Stop all services
make health       # Check if all services are responding
make logs         # View logs from all services
make clean        # Clean up containers and volumes
```

#### Service-Specific Commands
```bash
make frontend     # Start only frontend + dependencies
make backend-dev  # Run FastAPI locally (outside Docker)
make mol-adt      # Start only Haskell ADT service
make plutus       # Start only Plutus validator service
```

#### Development Tools
```bash
make backend-test    # Run backend tests
make backend-lint    # Run linting and type checking
make db-migrate      # Run database migrations
make db-reset        # Reset and migrate database
```

### Manual Development (without Makefile)

#### Start Full Stack
```bash
# Development with hot-reloading
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# Production mode
docker compose up -d
```

#### Individual Services
```bash
# Backend only (FastAPI)
cd packages/fastapi-backend && uv run fastapi dev

# Frontend only (Next.js)
cd packages/frontend && bun dev

# Haskell services
cabal run plutus-validator-service  # :3001
cabal run mol-adt-service          # :3002
```

### Service URLs
- **Frontend**: http://localhost:3000
- **FastAPI API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Molecular ADT**: http://localhost:3002
- **Plutus Validators**: http://localhost:3001
- **IPFS Gateway**: http://localhost:8080
- **PostgreSQL**: localhost:5432

### Testing & Quality
```bash
# Run all tests
make test

# Backend-specific testing
make backend-test
make backend-lint

# Manual testing
docker compose exec fastapi-backend uv run pytest -v
docker compose exec fastapi-backend uv run ruff check
```

### Supporting links
- Open Reaction Database (ORD): schema → https://github.com/open-reaction-database/ord-schema • data → https://github.com/open-reaction-database/ord-data  
- Bio-Block (stakeholder advisory board): https://www.bio-block.org/  
- Etica.io traction: https://eticaintel.org/2024/01/03/period-25-dec-28th-2023-jan-4th-2024/, need to find the first request, special thanks to https://github.com/kevin-wad for all of your support, and apologies for the delay  
- License: Apache-2.0 (proto libs, validators, demo & docs)

### Contribute
1) Open an issue (Plutus/validators, Haskell ADT, UI).  
2) Fork and PR (keep changes small & tested).  
3) Join discussions (enable GitHub Discussions in repo settings).
