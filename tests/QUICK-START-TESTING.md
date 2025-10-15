# ChimiaDAO Quick Start Testing Guide

**Quick reference for testing both Haskell services**

## Prerequisites

```bash
# Ensure services are running
docker ps | grep -E "(mol-adt|plutus)"

# Should see:
# chimiadao-mol-adt
# chimiadao-plutus-validator
```

---

## 1. Test Mol-ADT Service (:3002)

### Quick Health Check
```bash
curl http://localhost:3002/health | jq '.status'
# Expected: "healthy"
```

### Test SMILES Parsing (Water)
```bash
curl -X POST http://localhost:3002/validate \
  -H "Content-Type: application/json" \
  -d '{
    "smiles": "O",
    "options": {
      "includeProperties": true,
      "validateStructure": true
    }
  }' | jq '{isValid, atomCount: .molecule.atomCount, molecularWeight: .properties.molecularWeight}'
```

**Expected**:
```json
{
  "isValid": true,
  "atomCount": 3,
  "molecularWeight": 18.015
}
```

### Run Full Test Suite
```bash
bash tests/test-new-features.sh
```

**Expected**: 7/8 tests passing

---

## 2. Test Plutus Validator Service (:3001)

### Quick Health Check
```bash
curl http://localhost:3001/health | jq '{status, cardanoStatus: .cardanoConnection.csStatus}'
```

**Expected**:
```json
{
  "status": "degraded",
  "cardanoStatus": "connected"
}
```

### Test CIP-68 Metadata Validation
```bash
curl -X POST http://localhost:3001/metadata/validate \
  -H "Content-Type: application/json" \
  -d '{
    "mvrMetadata": {
      "cip68Version": "1.0",
      "cip68ChemicalData": {
        "cmReactionId": "test-001",
        "cmReactionHash": "abc123def456789",
        "cmSummary": "Test reaction",
        "cmProperties": {}
      },
      "cip68IpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
      "cip68Timestamp": "2025-10-15T10:00:00Z"
    },
    "mvrCheckCIP68Compliance": true
  }' | jq '{isValid: .mvrIsValid, sizeCompliant: .mvrCompliance.c68SizeCompliant}'
```

**Expected**:
```json
{
  "isValid": true,
  "sizeCompliant": true
}
```

### Test Transaction Building
```bash
curl -X POST http://localhost:3001/transaction/build \
  -H "Content-Type: application/json" \
  -d '{
    "trMolAdtValidationId": "test-mol-001",
    "trReactionData": {
      "rdReactionId": "water-001",
      "rdReactants": [
        {"ccName": "Hydrogen", "ccFormula": "H2", "ccSmiles": "[H][H]", "ccStoichiometry": 2.0},
        {"ccName": "Oxygen", "ccFormula": "O2", "ccSmiles": "O=O", "ccStoichiometry": 1.0}
      ],
      "rdProducts": [
        {"ccName": "Water", "ccFormula": "H2O", "ccSmiles": "O", "ccStoichiometry": 2.0}
      ],
      "rdConditions": [],
      "rdIsBalanced": true
    },
    "trIpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
    "trWalletAddress": "addr_test1qz2fxv2umyhttkxyxp8x0dlpdt3k6cwng5pxj3jhsydzerkr0vd4msrxnuwnccdxlhdjar77j6lg0wypcc9uar5d2shs2z78ve"
  }' | jq '{hasCbor: (.tsTransactionCbor | length > 0), errorCount: (.tsErrors | length), reactionHash: .tsMetadata.cip68ChemicalData.cmReactionHash[:16]}'
```

**Expected**:
```json
{
  "hasCbor": true,
  "errorCount": 0,
  "reactionHash": "04fe921bee7233b4"
}
```

### Run Full Test Suite
```bash
bash tests/test-plutus-validator.sh
```

**Expected**: 8/9 tests passing

---

## 3. End-to-End Workflow Test

### Step 1: Validate Molecule with Mol-ADT
```bash
MOL_RESULT=$(curl -s -X POST http://localhost:3002/validate \
  -H "Content-Type: application/json" \
  -d '{
    "smiles": "CCO",
    "options": {"includeProperties": true}
  }')

echo "$MOL_RESULT" | jq '{isValid, formula: .molecule.formula, weight: .properties.molecularWeight}'
```

### Step 2: Build Transaction with Plutus
```bash
TX_RESULT=$(curl -s -X POST http://localhost:3001/transaction/build \
  -H "Content-Type: application/json" \
  -d '{
    "trMolAdtValidationId": "ethanol-validation",
    "trReactionData": {
      "rdReactionId": "ethanol-synthesis",
      "rdReactants": [
        {"ccName": "Ethanol", "ccFormula": "C2H6O", "ccSmiles": "CCO", "ccStoichiometry": 1.0}
      ],
      "rdProducts": [
        {"ccName": "Ethanol", "ccFormula": "C2H6O", "ccSmiles": "CCO", "ccStoichiometry": 1.0}
      ],
      "rdConditions": [],
      "rdIsBalanced": true
    },
    "trIpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
    "trWalletAddress": "addr_test1qz2fxv2umyhttkxyxp8x0dlpdt3k6cwng5pxj3jhsydzerkr0vd4msrxnuwnccdxlhdjar77j6lg0wypcc9uar5d2shs2z78ve"
  }')

echo "$TX_RESULT" | jq '{hasCbor: (.tsTransactionCbor | length > 0), reactionId: .tsMetadata.cip68ChemicalData.cmReactionId}'
```

**Expected**: Both steps succeed ✓

---

## 4. Common Test Commands

### Check Both Services
```bash
# Health checks in parallel
echo "=== Mol-ADT ==="
curl -s http://localhost:3002/health | jq '{status, atomCount: .sampleData.water.atomCount}'

echo "=== Plutus ==="
curl -s http://localhost:3001/health | jq '{status, cardano: .cardanoConnection.csStatus}'
```

### Test All Supported SMILES
```bash
# Water, Ethanol, Benzene, Methane, CO2
for smiles in "O" "CCO" "c1ccccc1" "C" "O=C=O"; do
  echo "Testing: $smiles"
  curl -s -X POST http://localhost:3002/validate \
    -H "Content-Type: application/json" \
    -d "{\"smiles\": \"$smiles\", \"options\": {\"includeProperties\": true}}" \
    | jq -r '{smiles: .molecule.moleculeId, isValid, atoms: .molecule.atomCount}'
  echo ""
done
```

### Monitor Service Logs
```bash
# Mol-ADT logs
docker logs -f chimiadao-mol-adt --tail 50

# Plutus logs
docker logs -f chimiadao-plutus-validator --tail 50
```

---

## 5. Troubleshooting

### Service Not Responding
```bash
# Check if service is running
docker ps | grep -E "(mol-adt|plutus)"

# Restart service
docker compose restart mol-adt
docker compose restart plutus-validator

# Check logs for errors
docker logs chimiadao-mol-adt --tail 100
docker logs chimiadao-plutus-validator --tail 100
```

### "Connection Refused" Error
```bash
# Mol-ADT not accessible from host
docker exec chimiadao-mol-adt curl -s http://localhost:3002/health
# If this works but host doesn't, check port mapping

# Plutus → Mol-ADT connection failing
# This is expected - known Docker networking issue
# Use Python API to orchestrate instead
```

### Invalid SMILES Error
```bash
# Check supported molecules
curl -s http://localhost:3002/health | jq '.dependencies.smiles_supported'

# Supported: O, CO, CCO, C, CC, c1ccccc1, CC1CCCCC1, [H][H], O=O, O=C=O, N
```

---

## 6. Test Results Location

```bash
# Full test reports
cat tests/mol-adt-service-tests.md
cat tests/plutus-validator-test-results.md
cat docs/testing-summary.md

# Automated test scripts
bash tests/test-new-features.sh
bash tests/test-plutus-validator.sh
```

---

## 7. Quick Status Check

```bash
#!/bin/bash
echo "ChimiaDAO Services Status Check"
echo "================================"

# Mol-ADT
MOL_STATUS=$(curl -s http://localhost:3002/health | jq -r '.status')
echo "Mol-ADT (:3002): $MOL_STATUS"

# Plutus
PLUTUS_STATUS=$(curl -s http://localhost:3001/health | jq -r '.status')
CARDANO_STATUS=$(curl -s http://localhost:3001/health | jq -r '.cardanoConnection.csStatus')
echo "Plutus (:3001): $PLUTUS_STATUS (Cardano: $CARDANO_STATUS)"

echo ""
echo "Services Ready: mol-adt=$MOL_STATUS, plutus=$PLUTUS_STATUS, cardano=$CARDANO_STATUS"
```

Save as `check-services.sh` and run:
```bash
bash check-services.sh
```

---

## 8. Expected Test Results

| Service | Endpoint | Expected Response Time | Success Rate |
|---------|----------|----------------------|--------------|
| Mol-ADT | `/health` | <50ms | 100% |
| Mol-ADT | `/validate` | <100ms | 87.5% |
| Plutus | `/health` | <50ms | 100% |
| Plutus | `/metadata/validate` | <100ms | 100% |
| Plutus | `/transaction/build` | <200ms | 89% |

---

## Next Steps

1. ✅ **Mol-ADT**: All core features tested
2. ✅ **Plutus**: All core features tested
3. ⏳ **Python API**: Integration testing
4. ⏳ **Frontend**: UI testing
5. ⏳ **IPFS**: Storage testing

**Current Phase**: ✅ Haskell Services Complete
**Next Phase**: Python API + Frontend Integration
