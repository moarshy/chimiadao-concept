# ChimiaDAO Microservice User Flows

This document explains how each microservice in the ChimiaDAO architecture interacts through specific user workflows.

## Architecture Overview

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

## User Flow 1: Submitting a New Chemical Reaction

**Participants:**
- **User**: Chemist using the web interface
- **Next.js Frontend** (:3000): User interface
- **Python API** (:8000): Main orchestrator
- **Mol-ADT Service** (:3002): Molecular validation
- **Plutus Validator** (:3001): Blockchain validation
- **IPFS** (:5001): Decentralized storage
- **PostgreSQL** (:5432): Database
- **Cardano Testnet**: Blockchain network

### Step-by-Step Flow:

1. **User opens reaction submission form**
   - Next.js frontend loads chemical drawing interface (ChemDoodle)

2. **User draws molecular structures**
   - Reactant molecules drawn in web interface
   - Product molecules drawn in web interface
   - Reaction conditions specified (temperature, pressure, catalysts)

3. **User clicks "Validate & Submit"**
   - Frontend converts drawings to SMILES notation
   - Sends data to Python API

4. **Python API receives submission**
   ```json
   POST /reactions/submit
   {
     "reactants": ["CCO", "CC(=O)O"],
     "products": ["CC(=O)OCC"],
     "conditions": {
       "temperature": "60C",
       "pressure": "1 atm",
       "catalyst": "H2SO4"
     }
   }
   ```

5. **Molecular validation (ADT Service)**
   - Python API calls Mol-ADT Service for each molecule
   - ADT Service converts SMILES to Haskell Algebraic Data Types
   - Validates molecular structure using type system
   ```json
   POST /validate-molecule
   Response: {"valid": true, "adt_representation": "...", "errors": []}
   ```

6. **Reaction analysis (ADT Service)**
   - Validates stoichiometry and atom conservation
   - Checks reaction feasibility
   ```json
   POST /analyze-reaction
   Response: {
     "valid": true,
     "balanced": true,
     "mechanism_hints": ["SN2", "acid_catalyzed"]
   }
   ```

7. **IPFS storage**
   - Python API stores complete reaction data on IPFS
   - Returns content hash for decentralized verification
   ```json
   Response: {"ipfs_hash": "QmXyZ123..."}
   ```

8. **Plutus validation**
   - Calls Plutus Validator Service to check blockchain rules
   - Validates against on-chain chemistry constraints
   ```json
   POST /validate-reaction
   Response: {"valid": true, "validator_hash": "abc123"}
   ```

9. **Transaction building**
   - Plutus service creates unsigned Cardano transaction
   - Includes CIP-68 metadata with IPFS hash
   ```json
   POST /build-transaction
   Response: {"tx_cbor": "84a400818258...", "tx_hash": "def456"}
   ```

10. **Database persistence**
    - Python API stores reaction record in PostgreSQL
    - Links user, IPFS hash, and validation status

11. **User confirmation**
    - Frontend shows validation success
    - Prompts user to sign transaction with Cardano wallet

12. **Blockchain submission**
    - User signs transaction
    - Frontend submits to Cardano testnet
    - Returns transaction ID

13. **Final update**
    - Python API updates database with transaction ID
    - User sees "Reaction recorded on-chain!" confirmation

## User Flow 2: Browsing & Verifying Existing Reactions

### Step-by-Step Flow:

1. **User opens reaction browser**
   - Next.js frontend loads reaction discovery interface

2. **Load reaction list**
   ```json
   GET /reactions?page=1&filter=organic&sort=recent
   ```

3. **Database query**
   - Python API queries PostgreSQL for matching reactions
   - Returns paginated results with metadata

4. **Display reaction cards**
   - Frontend shows thumbnail images of reactions
   - Includes validation status, date, and basic properties

5. **User clicks specific reaction**
   ```json
   GET /reactions/123
   ```

6. **Fetch detailed data**
   - Python API retrieves from database
   - Fetches full reaction data from IPFS using stored hash
   - Queries Cardano testnet for on-chain proof

7. **Verification display**
   - Frontend shows complete reaction details:
     - Molecular structures with 3D visualization
     - Reaction conditions and mechanism
     - Validation status from each service
     - On-chain proof and transaction link
     - IPFS verification and content integrity

## User Flow 3: Real-time Molecular Validation (During Drawing)

### Step-by-Step Flow:

1. **User starts drawing molecule**
   - ChemDoodle interface activated in Next.js frontend

2. **Real-time validation loop** (every bond/atom addition):
   - Frontend converts current drawing to SMILES
   - Sends to Python API for quick validation
   ```json
   POST /molecules/validate-live
   {"smiles": "CCO", "partial": true}
   ```

3. **ADT Service quick check**
   - Validates current structure using Haskell types
   - Checks for:
     - Valid chemical bonds
     - Correct atomic valences
     - Structural stability
   ```json
   Response: {
     "valid": true,
     "warnings": ["unstable_intermediate"],
     "suggestions": ["add_hydrogen"]
   }
   ```

4. **Real-time feedback**
   - Frontend shows immediate visual feedback:
     - ✅ Valid structure (green highlighting)
     - ❌ Invalid bond (red highlighting)
     - ⚠️ Unstable intermediate (yellow warning)

5. **Property calculation** (on completion):
   ```json
   POST /molecules/analyze-properties
   ```

6. **Advanced analysis** (ADT Service):
   - Calculates molecular properties:
     - Molecular weight
     - LogP (lipophilicity)
     - TPSA (topological polar surface area)
     - Toxicity predictions

7. **Property display**
   - Frontend shows molecule information panel
   - Real-time property updates as structure changes

## User Flow 4: Batch Reaction Import (Researcher Workflow)

### Step-by-Step Flow:

1. **Researcher uploads ORD file**
   - Open Reaction Database JSON format
   - Contains multiple reactions with standardized format

2. **File processing**
   ```json
   POST /reactions/batch-import
   Content-Type: multipart/form-data
   ```

3. **Parse ORD format**
   - Python API extracts reactions, molecules, and conditions
   - Validates JSON structure against ORD schema

4. **Batch validation loop** (for each reaction):

   a. **Molecular validation**
   ```json
   POST /validate-molecule (for all molecules in reaction)
   ```

   b. **Reaction analysis**
   ```json
   POST /analyze-reaction
   ```

   c. **If valid**:
   - Store on IPFS
   - Validate with Plutus service
   - Insert into PostgreSQL database

   d. **If invalid**:
   - Log detailed error
   - Continue with next reaction

5. **Import summary**
   ```json
   Response: {
     "imported": 45,
     "failed": 5,
     "errors": [
       {"reaction_id": "ORD-123", "error": "Invalid valence"},
       {"reaction_id": "ORD-124", "error": "Unbalanced equation"}
     ]
   }
   ```

6. **Results display**
   - Frontend shows import summary
   - Detailed error report for failed imports
   - Links to successfully imported reactions

## User Flow 5: Debugging Failed Validation

### Step-by-Step Flow:

1. **User encounters validation error**
   - Reaction submission fails with error message

2. **Debug mode activation**
   ```json
   POST /reactions/debug/456
   {"detailed_analysis": true}
   ```

3. **Detailed molecular analysis**
   ```json
   POST /validate-molecule (debug mode)
   Response: {
     "valid": false,
     "errors": [
       {
         "type": "valence_error",
         "atom": "Carbon-3",
         "expected_bonds": 4,
         "actual_bonds": 5,
         "suggestion": "Remove extra bond or change atom type"
       }
     ]
   }
   ```

4. **Reaction balance analysis**
   ```json
   POST /analyze-reaction (debug mode)
   Response: {
     "balanced": false,
     "missing_atoms": [{"element": "H", "count": 2}],
     "extra_atoms": [],
     "suggestions": [
       "Add 2 hydrogen atoms to products",
       "Check if water is produced as byproduct"
     ]
   }
   ```

5. **Plutus constraint analysis**
   ```json
   POST /validate-reaction (test mode)
   Response: {
     "valid": false,
     "plutus_errors": [
       {
         "constraint": "atom_conservation",
         "message": "Atom count mismatch: C6H6 + Br2 ≠ C6H5Br + HBr",
         "suggestion": "Balance the equation"
       }
     ]
   }
   ```

6. **Interactive debugging panel**
   - Frontend highlights problematic atoms in red
   - Shows missing/extra atoms with visual indicators
   - Provides step-by-step correction suggestions
   - Allows real-time fixes with immediate validation

7. **Guided correction process**
   - User makes suggested changes
   - Real-time validation shows progress
   - Green checkmarks appear as issues are resolved

## Key Microservice Responsibilities

### Next.js Frontend (:3000)
- **User Interface**: Chemical drawing tools, reaction browsers
- **Real-time Interaction**: Live validation feedback, property display
- **Wallet Integration**: Cardano wallet connection and transaction signing
- **Visualization**: 2D/3D molecular rendering, reaction mechanisms

### Python API (:8000)
- **Orchestration**: Coordinates all microservice calls
- **Business Logic**: User authentication, workflow management
- **Data Persistence**: PostgreSQL operations, IPFS coordination
- **API Gateway**: Single entry point for frontend requests

### Mol-ADT Service (:3002)
- **Type Safety**: Haskell ADT-based molecular validation
- **Chemical Analysis**: Property calculations, reaction feasibility
- **Format Conversion**: SMILES ↔ ADT transformations
- **Scientific Accuracy**: Leverages formal verification for correctness

### Plutus Validator Service (:3001)
- **Blockchain Logic**: On-chain validation rules and constraints
- **Transaction Building**: Cardano transaction construction with metadata
- **CIP-68 Compliance**: NFT metadata standards for chemical data
- **Smart Contract Interface**: Plutus script execution and validation

### IPFS (:5001)
- **Decentralized Storage**: Content-addressed chemical data storage
- **Data Integrity**: Cryptographic hashing for tamper-proof records
- **Availability**: Distributed storage with redundancy
- **Interoperability**: Standard content addressing across platforms

### PostgreSQL (:5432)
- **Relational Data**: User accounts, reaction registry, relationships
- **Query Performance**: Optimized indexes for chemical data searches
- **ACID Compliance**: Transactional integrity for critical operations
- **Metadata Storage**: IPFS hashes, transaction IDs, validation status

## Integration Patterns

### Service Discovery
- All services communicate via HTTP APIs
- Docker Compose provides service name resolution
- Health checks ensure service availability

### Error Handling
- Graceful degradation when services are unavailable
- Detailed error messages with service-specific context
- Retry mechanisms for transient failures

### Data Flow
- **Write Path**: Frontend → Python API → Specialized Services → Storage
- **Read Path**: Frontend → Python API → Database/IPFS → Response
- **Validation Path**: Multiple service calls with aggregated results

### Security
- API authentication between services
- Input sanitization at service boundaries
- Secure handling of blockchain private keys
- CORS configuration for frontend-backend communication