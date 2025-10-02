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

    F->>P: 6. POST /reactions/submit
    Note over P: {reactants: [SMILES], products: [SMILES], conditions: {...}}

    P->>M: 7. POST /validate-molecule (for each molecule)
    Note over M: Converts SMILES → Haskell ADT
    M-->>P: 8. {valid: true, adt_representation: "..."}

    P->>M: 9. POST /analyze-reaction
    Note over M: Validates stoichiometry, atom conservation
    M-->>P: 10. {valid: true, balanced: true, mechanism_hints: [...]}

    P->>I: 11. Store reaction data on IPFS
    I-->>P: 12. Returns IPFS hash: "Qm..."

    P->>V: 13. POST /validate-reaction
    Note over V: Plutus validator checks reaction rules
    V-->>P: 14. {valid: true, validator_hash: "abc123"}

    P->>V: 15. POST /build-transaction
    Note over V: Builds Cardano transaction with CIP-68 metadata
    V-->>P: 16. Returns unsigned transaction CBOR

    P->>D: 17. INSERT reaction record
    Note over D: Stores: user_id, ipfs_hash, validation_status

    P-->>F: 18. {status: "validated", ipfs_hash: "Qm...", tx_cbor: "..."}

    F->>U: 19. Shows "Reaction Validated!" + wallet prompt
    U->>F: 20. Signs transaction with Cardano wallet
    F->>C: 21. Submits signed transaction to Cardano testnet
    C-->>F: 22. Transaction ID: "tx123..."

    P->>D: 23. UPDATE reaction with tx_id
    F->>U: 24. Shows success: "Reaction recorded on-chain!"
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
    F->>P: 2. GET /reactions?page=1&filter=organic

    P->>D: 3. SELECT reactions with filters
    D-->>P: 4. Returns reaction list with metadata

    P-->>F: 5. {reactions: [{id, name, ipfs_hash, tx_id, validation_status}]}
    F->>U: 6. Displays reaction cards with thumbnails

    U->>F: 7. Clicks on specific reaction
    F->>P: 8. GET /reactions/123

    P->>D: 9. SELECT detailed reaction data
    P->>I: 10. GET reaction data from IPFS hash
    I-->>P: 11. Returns full reaction JSON

    P->>C: 12. Query transaction by tx_id
    C-->>P: 13. Returns on-chain validation proof

    P-->>F: 14. {reaction_details, ipfs_data, blockchain_proof}
    F->>U: 15. Shows detailed view with:
    Note over U: - Molecular structures<br/>- Reaction conditions<br/>- Validation status<br/>- On-chain proof<br/>- IPFS verification
```

## User Flow 3: Real-time Molecular Validation (During Drawing)

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Next.js Frontend (:3000)
    participant P as Python API (:8000)
    participant M as Mol-ADT Service (:3002)

    U->>F: 1. Starts drawing molecule in ChemDoodle

    loop Every bond/atom addition
        F->>F: 2. Convert drawing to SMILES
        F->>P: 3. POST /molecules/validate-live

        P->>M: 4. POST /validate-molecule
        Note over M: Quick ADT validation:<br/>- Valid bonds<br/>- Correct valences<br/>- Stable structure
        M-->>P: 5. {valid: boolean, errors: [string]}

        P-->>F: 6. Validation result
        F->>U: 7. Real-time feedback:
        Note over U: ✅ Valid structure<br/>❌ Invalid bond<br/>⚠️ Unstable intermediate
    end

    U->>F: 8. Completes molecule drawing
    F->>P: 9. POST /molecules/analyze-properties

    P->>M: 10. POST /molecule-properties
    Note over M: Calculate:<br/>- Molecular weight<br/>- LogP<br/>- TPSA<br/>- Toxicity predictions
    M-->>P: 11. Returns computed properties

    P-->>F: 12. Property data
    F->>U: 13. Shows molecule info panel with properties
```

## User Flow 4: Batch Reaction Import (Researcher Workflow)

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

## Service Interaction Patterns

### Validation Chain
Most workflows follow a similar validation pattern:
1. **Frontend validation** (basic UI checks)
2. **Molecular ADT validation** (type-safe structure verification)
3. **Chemical analysis** (stoichiometry, feasibility)
4. **Plutus validation** (blockchain constraints)
5. **Storage & persistence** (IPFS + PostgreSQL)

### Error Handling
Each service provides detailed error information that flows back through the chain:
- **Mol-ADT Service**: Chemical structure errors with atom-level precision
- **Plutus Validator**: Blockchain constraint violations
- **Python API**: Business logic errors and validation aggregation
- **Frontend**: User-friendly error presentation with correction suggestions

### Performance Optimizations
- **Real-time validation**: Lightweight checks during user interaction
- **Batch processing**: Efficient handling of multiple reactions
- **Caching**: Frequently accessed validation results cached at API layer
- **Async processing**: Non-blocking operations for better user experience