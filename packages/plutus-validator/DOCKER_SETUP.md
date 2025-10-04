# Plutus Validator Service - Docker Setup Guide

This guide will help you set up the Plutus Validator Service for Docker deployment with complete Cardano testnet integration.

## Prerequisites

- Docker and Docker Compose installed
- Blockfrost API account (free tier available)

## Quick Start

1. **Get your Blockfrost API Key**:
   - Visit [Blockfrost.io](https://blockfrost.io/)
   - Create a free account
   - Generate a new project for either:
     - **Preview Testnet** (recommended for development)
     - **Preprod Testnet** (for pre-production testing)

2. **Configure Environment Variables**:
   ```bash
   # Copy the sample environment file
   cp .env.sample .env

   # Edit .env and add your Blockfrost API key
   BLOCKFROST_API_KEY=your_blockfrost_api_key_here
   CARDANO_NETWORK=preview
   ```

3. **Start the Full Stack**:
   ```bash
   # From the root directory
   docker compose up -d
   ```

4. **Verify Service Health**:
   ```bash
   # Check all services are running
   docker compose ps

   # Check plutus-validator logs (internal service)
   docker compose logs plutus-validator

   # Test the health endpoint via FastAPI (plutus-validator not directly exposed)
   curl http://localhost:8000/health/
   ```

## Environment Variables

The Plutus Validator service supports the following environment variables:

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `BLOCKFROST_API_KEY` | Blockfrost API key for blockchain integration | `preview1234567890abcdef` |

### Optional Variables

| Variable | Description | Default | Options |
|----------|-------------|---------|---------|
| `PORT` | Service port | `3001` | Any valid port number |
| `HOST` | Service host | `localhost` | Any valid hostname |
| `LOG_LEVEL` | Logging verbosity | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `CARDANO_NETWORK` | Cardano testnet selection | `preview` | `preview`, `preprod` |
| `MOL_ADT_URL` | Molecular ADT service URL | `http://localhost:3002` | Any valid URL |
| `NODE_SOCKET_PATH` | Cardano node socket path | `/tmp/node.socket` | Any valid file path |

### Example .env Configuration

```env
# Required
BLOCKFROST_API_KEY=preview1234567890abcdef

# Optional - Network Selection
CARDANO_NETWORK=preview

# Optional - Service Configuration
PORT=3001
LOG_LEVEL=INFO
MOL_ADT_URL=http://mol-adt:3002
```

## Network Configuration

### Preview Testnet (Recommended)
- Network Magic: `2`
- Blockfrost URL: `https://cardano-preview.blockfrost.io/api/v0`
- Best for: Development and testing
- Faucet: [Testnets Cardano Faucet](https://testnets.cardano.org/en/testnets/cardano/tools/faucet/)

### Preprod Testnet
- Network Magic: `1`
- Blockfrost URL: `https://cardano-preprod.blockfrost.io/api/v0`
- Best for: Pre-production validation
- Faucet: [Testnets Cardano Faucet](https://testnets.cardano.org/en/testnets/cardano/tools/faucet/)

## Service Architecture & Port Security

For security, only user-facing services expose ports:

### 🌐 **Externally Accessible** (Browser/API access):
- **Frontend**: `http://localhost:3000` - User interface
- **FastAPI Backend**: `http://localhost:8000` - Main API
- **IPFS API**: `http://localhost:5001` - Development/debugging
- **IPFS Gateway**: `http://localhost:8080` - Alternative IPFS access

### 🔒 **Internal Only** (Docker network communication):
- **plutus-validator**: `http://plutus-validator:3001` - Blockchain service
- **mol-adt**: `http://mol-adt:3002` - Chemistry validation
- **postgres**: `postgres:5432` - Database
- **ipfs**: `ipfs:5001` - Internal IPFS API

## Health Check Validation

Check service health through the main API:

```bash
# System health check
curl http://localhost:8000/health/

# Expected response includes status of all services:
{
  "status": "healthy",
  "services": {
    "plutus_validator": "connected",
    "mol_adt": "connected",
    "database": "connected",
    "ipfs": "connected"
  }
}
```

## Docker Build Process

The service uses a multi-stage Docker build:

1. **Build Stage**: Compiles Haskell code using GHC 9.6.7
2. **Runtime Stage**: Minimal Debian image with only runtime dependencies

### Manual Build (Optional)

```bash
# Build just the plutus-validator service
docker build packages/plutus-validator/ -t plutus-validator:local

# Run standalone (requires mol-adt service)
docker run -p 3001:3001 \
  -e BLOCKFROST_API_KEY=your_key_here \
  -e CARDANO_NETWORK=preview \
  plutus-validator:local
```

## Integration Testing

### Full Stack Verification

```bash
# 1. Start all services
docker compose up -d

# 2. Wait for services to be healthy (90s for plutus-validator)
docker compose ps

# 3. Test chemical validation through main API
curl -X POST http://localhost:8000/api/chemistry/validate \
  -H "Content-Type: application/json" \
  -d '{
    "reactants": [{"smiles": "CCO"}],
    "products": [{"smiles": "CC=O"}],
    "conditions": {"temperature": 298.15}
  }'

# 4. Verify blockchain connectivity
curl http://localhost:8000/health/ | jq .services
```

### Individual Service Testing

```bash
# Test main API (includes all service health)
curl http://localhost:8000/health/

# Test frontend
curl http://localhost:3000/

# Test internal services via logs (not directly accessible)
docker compose logs plutus-validator
docker compose logs mol-adt

# Test PostgreSQL connection (internal only)
docker compose exec postgres psql -U chimia -c "SELECT version();"

# Test IPFS node
curl http://localhost:5001/api/v0/version
```

## Troubleshooting

### Common Issues

#### 1. Missing Blockfrost API Key
**Error**: `BLOCKFROST_API_KEY environment variable is required`

**Solution**:
```bash
# Add to .env file
echo "BLOCKFROST_API_KEY=your_actual_key" >> .env
docker compose restart plutus-validator
```

#### 2. Service Won't Start
**Error**: Container exits immediately

**Solution**:
```bash
# Check logs for specific error
docker compose logs plutus-validator

# Common fixes:
# - Verify .env file exists and has correct values
# - Check port 3001 isn't already in use
# - Ensure Docker has enough memory (4GB+ recommended)
```

#### 3. Blockfrost API Errors
**Error**: `Failed to connect to Cardano node: HTTP 403`

**Solution**:
- Verify API key is correct
- Ensure API key matches the selected network (preview/preprod)
- Check Blockfrost account hasn't exceeded free tier limits

#### 4. Build Timeouts
**Error**: Build fails during Haskell compilation

**Solution**:
```bash
# Increase Docker build timeout
docker compose build --build-arg BUILDKIT_PROGRESS=plain plutus-validator

# Or build with more resources
docker compose build --memory=4g plutus-validator
```

### Log Analysis

```bash
# View real-time logs
docker compose logs -f plutus-validator

# Check startup configuration
docker compose logs plutus-validator | grep "Configuration loaded"

# Monitor health checks
docker compose logs plutus-validator | grep "health"
```

### Network Connectivity Tests

```bash
# Test Blockfrost connectivity from container
docker compose exec plutus-validator curl -H "project_id: $BLOCKFROST_API_KEY" \
  https://cardano-preview.blockfrost.io/api/v0/network

# Test internal service connectivity
docker compose exec plutus-validator curl http://mol-adt:3002/health
```

## Performance Considerations

- **Startup Time**: Allow 90 seconds for Haskell service compilation
- **Memory Usage**: Minimum 2GB RAM recommended
- **Build Time**: Initial build takes 5-10 minutes depending on system
- **Network Latency**: Blockfrost API calls add 100-500ms latency

## Security Notes

- Never commit actual API keys to version control
- Use `.env` file for local development only
- For production, use Docker secrets or environment injection
- The service runs as non-root user in container for security

## Next Steps

After successful setup:

1. **Explore API endpoints**: Visit http://localhost:3001 for API documentation
2. **Test chemical validation**: Submit real molecular data through the frontend
3. **Monitor blockchain integration**: Watch testnet transactions in Blockfrost dashboard
4. **Scale services**: Adjust `docker-compose.yml` for production deployment

For additional help, check the main project README or open an issue in the repository.