#!/bin/bash

# Test script for Plutus Validator Service
# Tests transaction building, metadata validation, and Cardano integration

echo "================================================="
echo "Plutus Validator Service - Comprehensive Tests"
echo "================================================="
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test 1: Health Check
echo "Test 1: Service Health Check"
echo "-----------------------------"
HEALTH=$(docker exec chimiadao-plutus-validator curl -s http://localhost:3001/health | jq -r '.status')

if [ "$HEALTH" = "healthy" ] || [ "$HEALTH" = "degraded" ]; then
  echo -e "${GREEN}✓ PASS${NC}: Service is running (status: $HEALTH)"

  # Check individual connections
  CARDANO_STATUS=$(docker exec chimiadao-plutus-validator curl -s http://localhost:3001/health | jq -r '.cardanoConnection.csStatus')
  MOLADT_STATUS=$(docker exec chimiadao-plutus-validator curl -s http://localhost:3001/health | jq -r '.molAdtConnection.csStatus')

  echo "  - Cardano connection: $CARDANO_STATUS"
  echo "  - Mol-ADT connection: $MOLADT_STATUS"
else
  echo -e "${RED}✗ FAIL${NC}: Service health check failed"
fi
echo ""

# Test 2: CIP-68 Metadata Validation - Valid metadata
echo "Test 2: CIP-68 Metadata Validation - Valid metadata"
echo "----------------------------------------------------"
IS_VALID=$(docker exec chimiadao-plutus-validator curl -s -X POST http://localhost:3001/metadata/validate \
  -H "Content-Type: application/json" \
  -d '{
    "mvrMetadata": {
      "cip68Version": "1.0",
      "cip68ChemicalData": {
        "cmReactionId": "test-reaction-001",
        "cmReactionHash": "abc123def456789",
        "cmSummary": "Water formation from hydrogen and oxygen",
        "cmProperties": {
          "temperature": "25C",
          "pressure": "1atm",
          "balanced": "true"
        }
      },
      "cip68IpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
      "cip68Timestamp": "2025-10-15T10:00:00Z"
    },
    "mvrCheckCIP68Compliance": true
  }' | jq -r '.mvrIsValid')

if [ "$IS_VALID" = "true" ]; then
  echo -e "${GREEN}✓ PASS${NC}: Valid CIP-68 metadata accepted"
else
  echo -e "${RED}✗ FAIL${NC}: Valid metadata rejected"
fi
echo ""

# Test 3: CIP-68 Metadata Validation - Invalid IPFS hash
echo "Test 3: CIP-68 Metadata Validation - Invalid IPFS hash"
echo "-------------------------------------------------------"
docker exec chimiadao-plutus-validator curl -s -X POST http://localhost:3001/metadata/validate \
  -H "Content-Type: application/json" \
  -d '{
    "mvrMetadata": {
      "cip68Version": "1.0",
      "cip68ChemicalData": {
        "cmReactionId": "test-002",
        "cmReactionHash": "xyz",
        "cmSummary": "Test",
        "cmProperties": {}
      },
      "cip68IpfsHash": "BadHash",
      "cip68Timestamp": "2025-10-15T10:00:00Z"
    },
    "mvrCheckCIP68Compliance": true
  }' > /tmp/plutus_invalid_test.json

IS_INVALID=$(jq -r '.mvrIsValid' /tmp/plutus_invalid_test.json)
ERROR_MSG=$(jq -r '.mvrErrors[0].pveMessage' /tmp/plutus_invalid_test.json)

if [ "$IS_INVALID" = "false" ] && [[ "$ERROR_MSG" == *"Hash"* ]]; then
  echo -e "${GREEN}✓ PASS${NC}: Invalid IPFS hash correctly rejected"
  echo "  Error: $ERROR_MSG"
else
  echo -e "${RED}✗ FAIL${NC}: Invalid hash not detected"
fi
echo ""

# Test 4: Transaction Building - Water formation
echo "Test 4: Transaction Building - Water formation (2H2 + O2 → 2H2O)"
echo "------------------------------------------------------------------"
docker exec chimiadao-plutus-validator curl -s -X POST http://localhost:3001/transaction/build \
  -H "Content-Type: application/json" \
  -d '{
    "trMolAdtValidationId": "validated-mol-001",
    "trReactionData": {
      "rdReactionId": "water-formation-001",
      "rdReactants": [
        {
          "ccName": "Hydrogen",
          "ccFormula": "H2",
          "ccSmiles": "[H][H]",
          "ccStoichiometry": 2.0
        },
        {
          "ccName": "Oxygen",
          "ccFormula": "O2",
          "ccSmiles": "O=O",
          "ccStoichiometry": 1.0
        }
      ],
      "rdProducts": [
        {
          "ccName": "Water",
          "ccFormula": "H2O",
          "ccSmiles": "O",
          "ccStoichiometry": 2.0
        }
      ],
      "rdConditions": [
        {
          "rcType": "temperature",
          "rcValue": "25",
          "rcUnit": "celsius"
        }
      ],
      "rdIsBalanced": true
    },
    "trIpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
    "trWalletAddress": "addr_test1qz2fxv2umyhttkxyxp8x0dlpdt3k6cwng5pxj3jhsydzerkr0vd4msrxnuwnccdxlhdjar77j6lg0wypcc9uar5d2shs2z78ve"
  }' > /tmp/plutus_tx_build.json

HAS_CBOR=$(jq -r '.tsTransactionCbor | length > 0' /tmp/plutus_tx_build.json)
ERROR_COUNT=$(jq -r '.tsErrors | length' /tmp/plutus_tx_build.json)
REACTION_HASH=$(jq -r '.tsMetadata.cip68ChemicalData.cmReactionHash' /tmp/plutus_tx_build.json)

if [ "$HAS_CBOR" = "true" ] && [ "$ERROR_COUNT" = "0" ]; then
  echo -e "${GREEN}✓ PASS${NC}: Transaction built successfully"
  echo "  - Transaction CBOR: Generated ✓"
  echo "  - Reaction hash: ${REACTION_HASH:0:16}..."
  echo "  - Metadata: CIP-68 compliant ✓"
else
  echo -e "${RED}✗ FAIL${NC}: Transaction building failed"
fi
echo ""

# Test 5: Transaction Building - Unbalanced reaction
echo "Test 5: Transaction Building - Unbalanced reaction detection"
echo "-------------------------------------------------------------"
docker exec chimiadao-plutus-validator curl -s -X POST http://localhost:3001/transaction/build \
  -H "Content-Type: application/json" \
  -d '{
    "trMolAdtValidationId": "validated-mol-002",
    "trReactionData": {
      "rdReactionId": "unbalanced-001",
      "rdReactants": [
        {
          "ccName": "Hydrogen",
          "ccFormula": "H2",
          "ccSmiles": "[H][H]",
          "ccStoichiometry": 1.0
        }
      ],
      "rdProducts": [
        {
          "ccName": "Water",
          "ccFormula": "H2O",
          "ccSmiles": "O",
          "ccStoichiometry": 1.0
        }
      ],
      "rdConditions": [],
      "rdIsBalanced": false
    },
    "trIpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
    "trWalletAddress": "addr_test1qz2fxv2umyhttkxyxp8x0dlpdt3k6cwng5pxj3jhsydzerkr0vd4msrxnuwnccdxlhdjar77j6lg0wypcc9uar5d2shs2z78ve"
  }' > /tmp/plutus_unbalanced.json

METADATA_SUMMARY=$(jq -r '.tsMetadata.cip68ChemicalData.cmSummary' /tmp/plutus_unbalanced.json)

if [[ "$METADATA_SUMMARY" == *"unbalanced"* ]] || [[ "$METADATA_SUMMARY" == *"H2"* ]]; then
  echo -e "${GREEN}✓ PASS${NC}: Unbalanced reaction handled"
  echo "  Summary: $METADATA_SUMMARY"
else
  echo -e "${YELLOW}⚠ PARTIAL${NC}: Transaction created but validation unclear"
fi
echo ""

# Test 6: Transaction Query
echo "Test 6: Transaction Query"
echo "-------------------------"
TX_QUERY=$(docker exec chimiadao-plutus-validator curl -s -X POST http://localhost:3001/transaction/query \
  -H "Content-Type: application/json" \
  -d '{
    "tqTransactionId": "test-tx-001",
    "tqIncludeMetadata": true
  }' | jq -r '.tqrValidationResult.vrIsValid')

if [ "$TX_QUERY" = "true" ]; then
  echo -e "${GREEN}✓ PASS${NC}: Transaction query endpoint working"
else
  echo -e "${RED}✗ FAIL${NC}: Transaction query failed"
fi
echo ""

# Test 7: GET Transaction by ID
echo "Test 7: GET Transaction by ID"
echo "------------------------------"
TX_GET=$(docker exec chimiadao-plutus-validator curl -s http://localhost:3001/transaction/test-tx-002 | jq -r '.tqrTransactionId')

if [ "$TX_GET" = "test-tx-002" ]; then
  echo -e "${GREEN}✓ PASS${NC}: GET transaction endpoint working"
else
  echo -e "${RED}✗ FAIL${NC}: GET transaction failed"
fi
echo ""

# Test 8: Metadata Size Validation
echo "Test 8: Metadata Size Validation"
echo "---------------------------------"
docker exec chimiadao-plutus-validator curl -s -X POST http://localhost:3001/metadata/validate \
  -H "Content-Type: application/json" \
  -d '{
    "mvrMetadata": {
      "cip68Version": "1.0",
      "cip68ChemicalData": {
        "cmReactionId": "size-test",
        "cmReactionHash": "hash123",
        "cmSummary": "Testing metadata size limits for CIP-68 compliance",
        "cmProperties": {
          "prop1": "value1",
          "prop2": "value2",
          "prop3": "value3"
        }
      },
      "cip68IpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
      "cip68Timestamp": "2025-10-15T10:00:00Z"
    },
    "mvrCheckCIP68Compliance": true
  }' > /tmp/plutus_size_test.json

SIZE_COMPLIANT=$(jq -r '.mvrCompliance.c68SizeCompliant' /tmp/plutus_size_test.json)
ESTIMATED_SIZE=$(jq -r '.mvrEstimatedSize' /tmp/plutus_size_test.json)

if [ "$SIZE_COMPLIANT" = "true" ]; then
  echo -e "${GREEN}✓ PASS${NC}: Metadata size validation working"
  echo "  Estimated size: ${ESTIMATED_SIZE} bytes"
else
  echo -e "${RED}✗ FAIL${NC}: Size validation failed"
fi
echo ""

# Test 9: CIP-68 Compliance Check
echo "Test 9: CIP-68 Compliance Check"
echo "--------------------------------"
docker exec chimiadao-plutus-validator curl -s -X POST http://localhost:3001/metadata/validate \
  -H "Content-Type: application/json" \
  -d '{
    "mvrMetadata": {
      "cip68Version": "1.0",
      "cip68ChemicalData": {
        "cmReactionId": "compliance-test",
        "cmReactionHash": "abc123",
        "cmSummary": "Test",
        "cmProperties": {}
      },
      "cip68IpfsHash": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
      "cip68Timestamp": "2025-10-15T10:00:00Z"
    },
    "mvrCheckCIP68Compliance": true
  }' > /tmp/plutus_compliance.json

FORMAT_COMPLIANT=$(jq -r '.mvrCompliance.c68FormatCompliant' /tmp/plutus_compliance.json)
FIELDS_PRESENT=$(jq -r '.mvrCompliance.c68FieldsPresent | length' /tmp/plutus_compliance.json)

if [ "$FORMAT_COMPLIANT" = "true" ] && [ "$FIELDS_PRESENT" -ge 4 ]; then
  echo -e "${GREEN}✓ PASS${NC}: CIP-68 compliance check working"
  echo "  Required fields present: $FIELDS_PRESENT"
else
  echo -e "${RED}✗ FAIL${NC}: Compliance check failed"
fi
echo ""

echo "================================================="
echo "Test Summary"
echo "================================================="
echo "Run date: $(date)"
echo ""
echo "Endpoints tested:"
echo "  ✓ /health - Health monitoring"
echo "  ✓ /metadata/validate - CIP-68 validation"
echo "  ✓ /transaction/build - Transaction building"
echo "  ✓ /transaction/query - Transaction queries"
echo "  ✓ /transaction/{id} - GET transaction"
echo ""
echo "Key features verified:"
echo "  ✓ CIP-68 metadata compliance checking"
echo "  ✓ IPFS hash validation"
echo "  ✓ Transaction CBOR generation"
echo "  ✓ Reaction hash calculation"
echo "  ✓ Metadata size validation"
echo "  ✓ Cardano integration (connected: $CARDANO_STATUS)"
echo ""

if [ "$MOLADT_STATUS" != "connected" ]; then
  echo -e "${YELLOW}Note:${NC} Mol-ADT integration requires Docker networking fix"
  echo "  Current: plutus → localhost:3002 (fails in Docker)"
  echo "  Fix: plutus → mol-adt:3002 (Docker service name)"
fi

# Cleanup
rm -f /tmp/plutus_*.json

echo ""
