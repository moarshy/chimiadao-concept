# ChimiaDAO Microservice Sequence Diagrams

This document contains the sequence diagrams for all major user flows in the ChimiaDAO system.

## User Flow 1: Submitting a New Chemical Reaction

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Next.js Frontend (:3000)
    participant P as Python API (:8000)
    participant M as Mol-ADT Service (:3002)
    participant V as Plutus Validator (:3001)
    participant I as IPFS (:5001)
    participant D as PostgreSQL (:5432)
    participant C as Cardano Testnet

    U->>F: 1. Opens reaction submission form
    U->>F: 2. Draws reactant molecules (ChemDoodle)
    U->>F: 3. Draws product molecules
    U->>F: 4. Sets reaction conditions (temp, pressure)
    U->>F: 5. Clicks "Validate & Submit"

    F->>P: 6. POST /reactions/validate
    Note over P: {reactant_smiles: [SMILES], product_smiles: [SMILES], catalyst_smiles: [], temperature: 298, pressure: 1.0, validate_feasibility: true, store_on_blockchain: true}

    P->>M: 7. POST /validate (for each molecule)
    Note over M: Converts SMILES → Haskell ADT
    M-->>P: 8. {isValid: true, molecule: {...}, properties: {...}}

    P->>M: 9. POST /reaction/analyze
    Note over M: Validates stoichiometry, atom conservation
    M-->>P: 10. {isFeasible: true, isBalanced: true, analysis: {...}}

    P->>I: 11. Store reaction data on IPFS
    I-->>P: 12. Returns IPFS hash: "Qm..."

    P->>V: 13. POST /metadata/validate
    Note over V: Validates CIP-68 metadata compliance
    V-->>P: 14. {isValid: true, metadata: {...}}

    P->>V: 15. POST /transaction/build
    Note over V: Builds Cardano transaction with CIP-68 metadata
    V-->>P: 16. Returns unsigned transaction CBOR

    P->>D: 17. INSERT reaction record
    Note over D: Stores: reaction_id, user_id, ipfs_hash, status, mol_adt_validation, plutus_validation

    P-->>F: 18. {reaction_id: "uuid", is_valid: true, status: "validated", mol_adt_result: {...}, plutus_result: {...}, ipfs_hash: "Qm..."}

    F->>U: 19. Shows "Reaction Validated!" + wallet prompt
    U->>F: 20. Signs transaction with Cardano wallet
    F->>C: 21. Submits signed transaction to Cardano testnet
    C-->>F: 22. Transaction ID: "tx123..."

    P->>D: 23. UPDATE reaction with transaction_hash
    F->>U: 24. Shows success: "Reaction recorded on-chain!"

    Note over U,C: For complex reactions (>3 reactants/products):<br/>API returns status: "processing" immediately<br/>Frontend polls GET /reactions/{id}/status for updates
```

## User Flow 2: Browsing & Verifying Existing Reactions

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Next.js Frontend (:3000)
    participant P as Python API (:8000)
    participant I as IPFS (:5001)
    participant D as PostgreSQL (:5432)
    participant C as Cardano Testnet

    U->>F: 1. Opens reaction browser
    F->>P: 2. GET /reactions?skip=0&limit=20&status_filter=validated

    P->>D: 3. SELECT reactions with filters (pagination and status)
    D-->>P: 4. Returns reaction list with metadata

    P-->>F: 5. [{id, name, reaction_type, status, ipfs_hash, transaction_hash, created_at, updated_at}]
    F->>U: 6. Displays reaction cards with thumbnails

    U->>F: 7. Clicks on specific reaction
    F->>P: 8. GET /reactions/{reaction_id}

    P->>D: 9. SELECT detailed reaction data by UUID
    D-->>P: 10. Returns complete reaction record with validation results

    alt If IPFS hash exists
        P->>I: 11. GET reaction data from IPFS
        I-->>P: 12. Returns full reaction JSON
    end

    alt If transaction_hash exists
        P->>V: 13. GET /transaction/{transaction_hash}
        V->>C: 14. Query Cardano blockchain
        C-->>V: 15. Returns on-chain transaction data
        V-->>P: 16. Returns transaction details
    end

    P-->>F: 17. {reaction: {...}, mol_adt_validation: {...}, plutus_validation: {...}, ipfs_data: {...}, blockchain_proof: {...}}
    F->>U: 18. Shows detailed view with:
    Note over U: - Molecular structures (reactants/products)<br/>- Reaction conditions (temp, pressure, solvent)<br/>- Validation status and errors<br/>- On-chain transaction proof<br/>- IPFS verification
```

## User Flow 3: Real-time Molecular Validation (During Drawing)

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Next.js Frontend (:3000)
    participant P as Python API (:8000)
    participant M as Mol-ADT Service (:3002)

    U->>F: 1. Starts drawing molecule in ChemDoodle

    loop Every bond/atom addition (debounced)
        F->>F: 2. Convert drawing to SMILES
        F->>P: 3. POST /molecules/validate/quick
        Note over P: {smiles: "CCO", validate_structure: true, calculate_properties: false}

        P->>M: 4. POST /validate
        Note over M: Quick ADT validation (minimal properties):<br/>- Valid bonds<br/>- Correct valences<br/>- Stable structure
        M-->>P: 5. {isValid: true, errors: [], molecule: {molecularFormula, molecularWeight}}

        P-->>F: 6. {is_valid: true, errors: [], molecular_formula: "C2H6O", molecular_weight: 46.07}
        F->>U: 7. Real-time feedback:
        Note over U: ✅ Valid structure<br/>❌ Invalid bond (with specific error)<br/>⚠️ Unstable intermediate
    end

    U->>F: 8. Completes molecule drawing
    F->>P: 9. POST /molecules/properties
    Note over P: {smiles: "CCO", properties: ["logP", "polarSurfaceArea", "rotableBonds"]}

    P->>M: 10. POST /properties
    Note over M: Calculate detailed properties:<br/>- Molecular weight<br/>- LogP<br/>- Polar surface area<br/>- Rotatable bonds<br/>- Heavy atom count
    M-->>P: 11. {moleculeId: "...", calculatedProperties: {...}, calculationTime: 0.05}

    P-->>F: 12. {properties: {molecularWeight: 46.07, logP: -0.18, polarSurfaceArea: 20.23, ...}}
    F->>U: 13. Shows molecule info panel with computed properties
```

## User Flow 4: Batch Reaction Import (Researcher Workflow)

> **⚠️ PLANNED FEATURE - Not Yet Implemented**
>
> This feature is scheduled for a future phase. The batch import endpoint and ORD file parsing functionality are not yet available in the current implementation.

```mermaid
sequenceDiagram
    participant R as Researcher
    participant F as Next.js Frontend (:3000)
    participant P as Python API (:8000)
    participant M as Mol-ADT Service (:3002)
    participant V as Plutus Validator (:3001)
    participant I as IPFS (:5001)
    participant D as PostgreSQL (:5432)

    R->>F: 1. Uploads ORD (Open Reaction Database) file
    F->>P: 2. POST /reactions/batch-import (with file)

    P->>P: 3. Parse ORD JSON format
    Note over P: Extract reactions, molecules, conditions

    loop For each reaction in batch
        P->>M: 4. POST /validate-molecule (all molecules)
        M-->>P: 5. ADT validation results

        P->>M: 6. POST /analyze-reaction
        M-->>P: 7. Reaction validation

        alt If valid
            P->>I: 8. Store on IPFS
            I-->>P: 9. IPFS hash

            P->>V: 10. POST /validate-reaction
            V-->>P: 11. Plutus validation

            P->>D: 12. INSERT reaction
        else If invalid
            P->>P: 13. Log error, continue
        end
    end

    P-->>F: 14. {imported: 45, failed: 5, errors: [...]}
    F->>R: 15. Shows import summary with error details
```

## User Flow 5: Debugging Failed Validation

> **⚠️ PLANNED FEATURE - Enhanced Debugging Not Yet Implemented**
>
> While error reporting is functional in the current implementation, the dedicated debug endpoint and interactive debugging panel shown below are planned for a future phase. Current error handling returns detailed errors through the standard validation endpoints.

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Next.js Frontend (:3000)
    participant P as Python API (:8000)
    participant M as Mol-ADT Service (:3002)
    participant V as Plutus Validator (:3001)

    U->>F: 1. Submits reaction → gets validation error
    F->>P: 2. POST /reactions/debug/456

    P->>M: 3. POST /validate-molecule (detailed mode)
    M-->>P: 4. {valid: false, errors: ["Invalid valence on Carbon-3"]}

    P->>M: 5. POST /analyze-reaction (debug mode)
    M-->>P: 6. {balanced: false, missing_atoms: ["H"], suggestions: [...]}

    P->>V: 7. POST /validate-reaction (test mode)
    V-->>P: 8. {valid: false, plutus_errors: ["Atom count mismatch"]}

    P-->>F: 9. Detailed error report:
    Note over F: - ADT validation errors<br/>- Atom balance issues<br/>- Plutus constraint violations<br/>- Suggested fixes

    F->>U: 10. Interactive debugging panel:
    Note over U: - Highlights problematic atoms<br/>- Shows missing/extra atoms<br/>- Suggests corrections<br/>- Allows step-by-step fixes
```

## User Flow 6: Async Validation with Status Polling (Complex Reactions)

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Next.js Frontend (:3000)
    participant P as Python API (:8000)
    participant BT as Background Task
    participant M as Mol-ADT Service (:3002)
    participant V as Plutus Validator (:3001)
    participant I as IPFS (:5001)
    participant D as PostgreSQL (:5432)

    U->>F: 1. Submits complex reaction (>3 reactants/products)
    F->>P: 2. POST /reactions/validate
    Note over P: {reactant_smiles: [4 reactants], product_smiles: [5 products], ...}

    P->>D: 3. CREATE reaction record with status: "processing"
    D-->>P: 4. Returns reaction_id

    P->>BT: 5. Schedule background validation task
    Note over BT: Task runs asynchronously

    P-->>F: 6. Immediate response
    Note over F: {reaction_id: "uuid", is_valid: false, status: "processing", estimated_completion_time: 30}

    F->>U: 7. Shows "Processing..." with progress indicator

    rect rgb(240, 240, 240)
        Note over F,D: Background validation process
        BT->>M: 8. Validate each molecule
        M-->>BT: 9. Validation results

        BT->>M: 10. Analyze reaction feasibility
        M-->>BT: 11. Analysis results

        BT->>I: 12. Store on IPFS
        I-->>BT: 13. IPFS hash

        BT->>V: 14. Validate metadata
        V-->>BT: 15. Plutus validation

        BT->>D: 16. UPDATE reaction status to "validated" or "failed"
    end

    loop Poll every 2 seconds
        F->>P: 17. GET /reactions/{reaction_id}/status
        P->>D: 18. SELECT reaction status
        D-->>P: 19. Current status
        P-->>F: 20. {reaction_id, status, mol_adt_validation, plutus_validation, errors}

        alt Status is "processing"
            F->>U: 21. Update progress indicator
        else Status is "validated" or "failed"
            F->>U: 22. Show final results
            Note over U: Stop polling
        end
    end
```

## Service Interaction Patterns

### Validation Chain
Most workflows follow this validation pattern:
1. **Frontend validation** (basic UI checks - SMILES format, required fields)
2. **Molecular ADT validation** (`POST /validate` to mol-adt) - Type-safe structure verification
3. **Chemical analysis** (`POST /reaction/analyze` to mol-adt) - Stoichiometry, feasibility
4. **Plutus validation** (`POST /metadata/validate` to plutus) - Blockchain constraints
5. **Storage & persistence** (IPFS + PostgreSQL) - Immutable data storage

### Error Handling
Each service provides detailed error information that flows back through the chain:
- **Mol-ADT Service** (:3002): Returns `{isValid: false, errors: [{errorCode, errorMessage}]}` for chemical structure errors
- **Plutus Validator** (:3001): Returns `{isValid: false, errors: [...]}` for blockchain constraint violations
- **Python API** (:8000): Aggregates errors and returns standardized `{is_valid, errors, status}` responses
- **Frontend** (:3000): User-friendly error presentation with specific error messages

### Performance Optimizations
- **Quick validation**: `POST /molecules/validate/quick` uses minimal property calculation for <200ms response
- **Async processing**: Complex reactions (>3 reactants/products) use background tasks with status polling
- **Request tracking**: All requests include correlation IDs for distributed tracing
- **Health monitoring**: All services expose `/health` endpoints for monitoring

### Actual API Endpoints Summary

**FastAPI Backend (:8000)**
- `POST /molecules/validate` - Full molecule validation with properties
- `POST /molecules/validate/quick` - Fast validation for real-time UI
- `POST /molecules/properties` - Calculate molecular properties
- `POST /reactions/validate` - Full reaction validation pipeline
- `POST /reactions/analyze` - Reaction feasibility analysis only
- `GET /reactions/` - List reactions (pagination, filtering)
- `GET /reactions/{id}` - Get reaction details
- `GET /reactions/{id}/status` - Poll validation status

**Mol-ADT Service (:3002)**
- `POST /validate` - Validate molecule structure
- `POST /properties` - Calculate molecular properties
- `POST /reaction/analyze` - Analyze chemical reaction
- `GET /samples` - List sample molecules

**Plutus Validator (:3001)**
- `POST /transaction/build` - Build Cardano transaction
- `POST /transaction/query` - Query blockchain transactions
- `POST /metadata/validate` - Validate CIP-68 metadata
- `GET /transaction/{id}` - Get transaction details