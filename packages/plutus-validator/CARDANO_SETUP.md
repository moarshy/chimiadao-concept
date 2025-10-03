# Cardano Blockchain Connection Setup

## Overview

The Plutus Validator Service now supports real Cardano blockchain connectivity using the Blockfrost API. This provides access to Preview testnet, Preprod testnet, and Mainnet.

## Prerequisites

1. **Blockfrost Account**: Create a free account at [blockfrost.io](https://blockfrost.io)
2. **API Key**: Get your project API key from the Blockfrost dashboard

## Setup Instructions

### 1. Get Blockfrost API Key

1. Visit [blockfrost.io](https://blockfrost.io) and create an account
2. Create a new project for Preview testnet
3. Copy your project API key (starts with `preview_...`)

### 2. Environment Configuration

Set your API key as an environment variable:

```bash
# For Preview testnet
export BLOCKFROST_API_KEY="preview_your_actual_api_key_here"

# For Preprod testnet
export BLOCKFROST_API_KEY="preprod_your_actual_api_key_here"

# For Mainnet
export BLOCKFROST_API_KEY="mainnet_your_actual_api_key_here"
```

### 3. Build and Run

```bash
# Build the service
cabal build

# Run with environment API key
cabal run plutus-validator-service

# Or run tests
cabal test
```

## Available Networks

### Preview Testnet (Recommended for Development)
- **Network Magic**: 2
- **Blockfrost URL**: `https://cardano-preview.blockfrost.io/api/v0`
- **API Key Format**: `preview_...`
- **Purpose**: Latest features testing

### Preprod Testnet
- **Network Magic**: 1
- **Blockfrost URL**: `https://cardano-preprod.blockfrost.io/api/v0`
- **API Key Format**: `preprod_...`
- **Purpose**: Production-like environment

### Mainnet (Production)
- **Network Magic**: 764824073
- **Blockfrost URL**: `https://cardano-mainnet.blockfrost.io/api/v0`
- **API Key Format**: `mainnet_...`
- **Purpose**: Live transactions with real ADA

## API Endpoints

The service now makes real Blockfrost API calls for:

- ✅ **Network Status**: `/network` - Check blockchain sync status
- ✅ **Latest Block**: `/blocks/latest` - Get current block info
- ✅ **UTxO Queries**: `/addresses/{address}/utxos` - Get address UTxOs
- ✅ **Transaction Submission**: `/tx/submit` - Submit signed transactions
- ✅ **Protocol Parameters**: `/epochs/latest/parameters` - Current protocol params

## Testing Connectivity

The service includes health checks that test Blockfrost connectivity:

```bash
# Check service health (includes Cardano connection test)
curl http://localhost:3001/health

# Expected response includes Cardano connection status
{
  "status": "healthy",
  "cardanoConnection": {
    "status": "connected",
    "responseTime": 150.5,
    "lastCheck": "2024-01-15T10:30:00Z"
  }
}
```

## Troubleshooting

### Common Issues

1. **"Invalid API Key"**: Ensure your `BLOCKFROST_API_KEY` environment variable is set correctly
2. **"Network unreachable"**: Check your internet connection and Blockfrost service status
3. **"Rate limited"**: Blockfrost has usage limits; consider upgrading your plan for high volume

### Rate Limits

- **Free Tier**: 10 requests/second, 100,000 requests/day
- **Paid Plans**: Higher limits available

### Debugging

Enable debug logging to see API requests:

```bash
# Set log level to debug
export PLUTUS_LOG_LEVEL=Debug
cabal run plutus-validator-service
```

## Security Notes

- ⚠️ **Never commit API keys** to version control
- 🔒 **Use environment variables** for API key storage
- 🛡️ **Rotate keys regularly** for production use
- 📝 **Monitor usage** in Blockfrost dashboard

## Next Steps

With Cardano connectivity established, you can now:

1. **Submit Real Transactions**: Build and submit transactions to Preview testnet
2. **Query Real UTxOs**: Get actual address balances and UTxO sets
3. **Monitor Network**: Track blockchain status and protocol updates
4. **Test Chemical Validations**: Use real blockchain for chemical reaction validation

For advanced usage, consider setting up your own Cardano node for maximum decentralization.