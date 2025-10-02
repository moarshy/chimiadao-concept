# Molecular ADT Service

A type-safe molecular representation and validation service for ChimiaDAO's on-chain verifiable chemistry platform. Built with Haskell and the chemalgprog library, implementing concepts from [arXiv:2501.13633](https://arxiv.org/abs/2501.13633).

## Overview

This service provides:
- **Molecular Structure Parsing**: SDF file format support using chemalgprog's robust parser
- **Type-Safe Validation**: Leverage Haskell's type system for compile-time molecular validation guarantees
- **Property Calculations**: LogP prediction, molecular descriptors, and chemical properties
- **RESTful API**: JSON-based HTTP endpoints for integration with Python backend and Next.js frontend
- **Sample Molecules**: Pre-loaded collection of common molecules (water, methane, hydrogen, benzene)

## Architecture

Built on top of the [mol-rep-haskell-bayes](https://github.com/oliverjgoldstein/Mol-Rep-Haskell-Bayes) (chemalgprog) library, this service bridges academic molecular representation research with practical web APIs.

### Core Dependencies
- **chemalgprog**: Molecular representation using algebraic data types
- **Servant**: Type-safe web API framework
- **Aeson**: JSON serialization/deserialization
- **Megaparsec**: SDF file parsing (via chemalgprog)

## API Endpoints

### Health Check
```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-01-02T10:30:00Z",
  "version": "0.1.0",
  "dependencies": {
    "chemalgprog": "git-latest",
    "servant": "0.19"
  }
}
```

### Molecular Validation
```http
POST /validate
```

**Request:**
```json
{
  "sdfContent": "H2O molecule SDF content here...",
  "smiles": null,
  "options": {
    "includeProperties": true,
    "validateStructure": true,
    "calculateDescriptors": true
  }
}
```

**Response:**
```json
{
  "isValid": true,
  "molecule": {
    "moleculeData": { ... },
    "moleculeId": "parsed-molecule",
    "atomCount": 3,
    "bondCount": 2,
    "systemCount": 0
  },
  "properties": {
    "molecularWeight": 18.015,
    "logP": -0.74,
    "polarAtomCount": 1,
    "heavyAtomCount": 1,
    "halogenCount": 0,
    "rotableBonds": 0
  },
  "errors": [],
  "warnings": []
}
```

### Property Calculation
```http
POST /properties
```

**Request:**
```json
{
  "molecule": { ... },
  "requestedProperties": ["MolecularWeight", "LogP", "TPSA"]
}
```

### Sample Molecules
```http
GET /samples
```

Returns available sample molecules:
```json
[
  {
    "moleculeId": "water",
    "atomCount": 3,
    "bondCount": 2,
    "systemCount": 0
  },
  {
    "moleculeId": "methane",
    "atomCount": 5,
    "bondCount": 4,
    "systemCount": 0
  }
]
```

### Specific Sample Molecule
```http
GET /samples/water
```

## Python Backend Integration

### Installation & Setup

```bash
# Install Haskell dependencies (requires GHC and Cabal)
cd packages/mol-adt
cabal update
cabal build

# Start the service
cabal run mol-adt-service
# Service runs on http://localhost:3002
```

### Python Client Example

```python
import requests
import json

# Service base URL
MOL_ADT_SERVICE = "http://localhost:3002"

# Health check
def check_service_health():
    response = requests.get(f"{MOL_ADT_SERVICE}/health")
    return response.json()

# Validate molecule using sample
def validate_sample_molecule(molecule_name):
    # Get sample molecule
    sample_response = requests.get(f"{MOL_ADT_SERVICE}/samples/{molecule_name}")
    if sample_response.status_code != 200:
        return None

    sample_mol = sample_response.json()

    # Validate with properties
    validation_request = {
        "sdfContent": None,
        "smiles": molecule_name,  # Use name for known molecules
        "options": {
            "includeProperties": True,
            "validateStructure": True,
            "calculateDescriptors": True
        }
    }

    response = requests.post(
        f"{MOL_ADT_SERVICE}/validate",
        json=validation_request,
        headers={"Content-Type": "application/json"}
    )

    return response.json()

# Validate SDF file content
def validate_sdf_molecule(sdf_content):
    validation_request = {
        "sdfContent": sdf_content,
        "smiles": None,
        "options": {
            "includeProperties": True,
            "validateStructure": True,
            "calculateDescriptors": True
        }
    }

    response = requests.post(
        f"{MOL_ADT_SERVICE}/validate",
        json=validation_request,
        headers={"Content-Type": "application/json"}
    )

    return response.json()

# Calculate properties for existing molecule
def calculate_properties(molecule_data, properties=None):
    if properties is None:
        properties = ["MolecularWeight", "LogP", "HeavyAtomCount"]

    request = {
        "molecule": molecule_data,
        "requestedProperties": properties
    }

    response = requests.post(
        f"{MOL_ADT_SERVICE}/properties",
        json=request,
        headers={"Content-Type": "application/json"}
    )

    return response.json()

# Example usage
if __name__ == "__main__":
    # Check service health
    health = check_service_health()
    print(f"Service status: {health['status']}")

    # Validate water molecule
    water_validation = validate_sample_molecule("water")
    print(f"Water validation: {water_validation['isValid']}")

    if water_validation['properties']:
        props = water_validation['properties']
        print(f"Water molecular weight: {props['molecularWeight']}")
        print(f"Water logP: {props['logP']}")
```

### FastAPI Integration Example

```python
from fastapi import FastAPI, HTTPException
import httpx
from typing import Optional

app = FastAPI()
MOL_ADT_SERVICE = "http://localhost:3002"

@app.post("/chemistry/validate")
async def validate_molecule(
    sdf_content: Optional[str] = None,
    molecule_name: Optional[str] = None
):
    async with httpx.AsyncClient() as client:
        if molecule_name:
            # Use known molecule name
            request_data = {
                "sdfContent": None,
                "smiles": molecule_name,
                "options": {
                    "includeProperties": True,
                    "validateStructure": True,
                    "calculateDescriptors": True
                }
            }
        elif sdf_content:
            # Use SDF content
            request_data = {
                "sdfContent": sdf_content,
                "smiles": None,
                "options": {
                    "includeProperties": True,
                    "validateStructure": True,
                    "calculateDescriptors": True
                }
            }
        else:
            raise HTTPException(400, "Either sdf_content or molecule_name required")

        response = await client.post(
            f"{MOL_ADT_SERVICE}/validate",
            json=request_data
        )

        if response.status_code != 200:
            raise HTTPException(500, "Molecular validation service error")

        return response.json()

@app.get("/chemistry/samples")
async def get_sample_molecules():
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{MOL_ADT_SERVICE}/samples")
        if response.status_code != 200:
            raise HTTPException(500, "Could not fetch sample molecules")
        return response.json()
```

## Development Commands

```bash
# Build the project
cabal build

# Run tests
cabal test

# Start development server
cabal run mol-adt-service

# Check project structure
tree packages/mol-adt

# Lint Haskell code (requires hlint)
hlint src/
```

## Molecular Data Formats

### Supported Input Formats
- **SDF (Structure-Data File)**: V2000 format subset
- **Known Molecule Names**: "water", "methane", "hydrogen", "benzene"
- **Chemical Formulas**: "H2O", "CH4", "H2", "C6H6"

### Future Extensions
- SMILES string parsing
- SELFIES notation support
- MOL file format
- Chemical database integration (PubChem, ChEMBL)

## Error Handling

The service provides detailed error reporting:

```json
{
  "isValid": false,
  "molecule": null,
  "properties": null,
  "errors": [
    {
      "errorCode": "PARSE_ERROR",
      "errorMessage": "Invalid SDF format at line 5",
      "atomContext": null,
      "context": "SDF_PARSING"
    }
  ],
  "warnings": []
}
```

Common error codes:
- `PARSE_ERROR`: Invalid file format or syntax
- `VALIDATION_ERROR`: Chemical structure validation failed
- `UNSUPPORTED_FORMAT`: Requested format not yet implemented
- `NO_INPUT`: Missing required input data

## Performance

- **Response Time**: <200ms for individual molecule validation
- **Concurrent Requests**: Supports multiple simultaneous validations
- **Memory Usage**: Optimized for efficient molecular representation
- **Caching**: In-memory caching for frequently accessed molecules

## Integration with ChimiaDAO Platform

This service integrates with:
- **Python Backend** (port 8000): Main application logic and database operations
- **Next.js Frontend** (port 3000): User interface and molecular drawing tools
- **Plutus Validators** (port 3001): On-chain verification contracts
- **IPFS Storage** (port 5001): Decentralized molecular data storage

## License

Apache 2.0 (Note: chemalgprog dependency uses AGPL v3.0)