# ChimiaDAO Architecture: mol-adt vs Plutus Services

## The Big Picture

ChimiaDAO uses a **separation of concerns** architecture where:
- **Mol-ADT Service** = Off-chain chemistry validation (fast, detailed)
- **Plutus Service** = On-chain verification (immutable, trustless)

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER SUBMITS REACTION                        │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      FRONTEND (Next.js :3000)                        │
│  • Chemical drawing tool (ChemDoodle/Ketcher)                        │
│  • Reaction submission form                                          │
│  • Wallet connection (Cardano)                                       │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   PYTHON API ORCHESTRATOR (:8000)                    │
│  • Main application logic                                            │
│  • Coordinates between services                                      │
│  • Manages database + IPFS                                           │
└─────────────────────────────────────────────────────────────────────┘
                    │                               │
        ┌───────────┴───────────┐       ┌──────────┴──────────┐
        ▼                       ▼       ▼                      ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│   MOL-ADT        │    │   PLUTUS         │    │   STORAGE        │
│   SERVICE        │    │   VALIDATORS     │    │   LAYER          │
│   :3002          │    │   :3001          │    │                  │
└──────────────────┘    └──────────────────┘    └──────────────────┘
   Off-chain              On-chain                IPFS + PostgreSQL
   Chemistry              Blockchain              Data persistence
```

---

## 🧪 Mol-ADT Service (:3002) - The Chemistry Expert

### Purpose
**Off-chain chemistry validation and computation**
- Fast, detailed molecular analysis
- No blockchain costs
- Can perform complex calculations
- Returns rich scientific data

### What It Does
1. **Validates molecular structures** (type-safe with Haskell ADTs)
   - Is this a valid molecule?
   - Are the bonds chemically feasible?
   - Does it follow valence rules?

2. **Converts SMILES to structured data**
   - Parses text notation like "CCO" → Ethanol molecule
   - Creates type-safe Haskell ADT representation
   - Currently supports 11 common molecules (expandable)

3. **Calculates molecular properties**
   - Molecular weight (18.015 for H₂O)
   - LogP (partition coefficient)
   - Surface area, bond order
   - Aromatic rings, rotatable bonds
   - Heavy atoms, halogens

4. **Analyzes chemical reactions**
   - Checks atom balance (conservation of mass)
   - Validates stoichiometry (2H₂ + O₂ → 2H₂O)
   - Suggests reaction mechanisms
   - Identifies unbalanced reactions

### Example Use Case
```bash
# User submits: "Is CCO (ethanol) a valid molecule with correct properties?"
curl -X POST http://localhost:3002/validate -d '{
  "smiles": "CCO",
  "options": {"includeProperties": true}
}'

# Mol-ADT responds in milliseconds:
{
  "isValid": true,
  "molecule": {"atomCount": 9, "bondCount": 8},
  "properties": {
    "molecularWeight": 46.069,
    "heavyAtomCount": 3,
    "rotableBonds": 1
  }
}
```

**Key Point**: No blockchain involvement, no ADA costs, instant response.

---

## 🔗 Plutus Validator Service (:3001) - The Blockchain Guardian

### Purpose
**On-chain verification and immutable record-keeping**
- Trustless validation (no central authority)
- Permanent blockchain storage
- Cryptographic proof of validity
- Transaction management

### What It Does
1. **Validates reactions on-chain**
   - Creates Plutus smart contracts (validators)
   - Checks if reaction meets blockchain rules
   - Verifies stoichiometry at transaction level
   - Ensures no double-spending of molecular "tokens"

2. **Builds Cardano transactions**
   - Creates UTxO transactions with reaction data
   - Attaches CIP-68 metadata (molecular information)
   - Manages ADA and native tokens
   - Signs with user's wallet

3. **Provides validator hashes**
   - Smart contract addresses for verification
   - Allows anyone to check validity
   - Immutable proof of validation

4. **Records on Cardano blockchain**
   - Permanent record: "Reaction X validated at block Y"
   - IPFS hash stored on-chain (links to full data)
   - Publicly verifiable by anyone

### Example Use Case
```bash
# After mol-adt validates, Python API calls Plutus:
curl -X POST http://localhost:3001/validate-reaction -d '{
  "reactionId": "rxn-123",
  "ipfsHash": "Qm...",
  "walletAddress": "addr1..."
}'

# Plutus validator:
# 1. Checks reaction validity rules
# 2. Creates Cardano transaction
# 3. Records on blockchain (costs ~0.5 ADA)
# 4. Returns transaction hash

{
  "txHash": "abc123...",
  "validatorAddress": "addr_test1...",
  "status": "confirmed"
}
```

**Key Point**: Blockchain involvement, costs ADA, permanent record, but slower.

---

## 🔄 The Complete Workflow

### Step-by-Step: User Submits "2H₂ + O₂ → 2H₂O"

1. **Frontend** (:3000)
   - User draws molecules or enters SMILES
   - Submits to Python API

2. **Python API** (:8000) - Orchestrator
   - Receives request
   - **First calls mol-adt** (:3002)

3. **Mol-ADT Service** (:3002) - Fast Validation
   ```
   ✓ Parse SMILES: H₂, O₂, H₂O
   ✓ Validate structures: All valid molecules
   ✓ Check atom balance:
     Reactants: H=4, O=2
     Products:  H=4, O=2
     ✓ BALANCED!
   ✓ Calculate properties
   ```
   - Returns in <100ms
   - No blockchain involved yet

4. **Python API Decision**
   - If mol-adt says INVALID → Reject immediately (save user's ADA)
   - If mol-adt says VALID → Store in PostgreSQL + IPFS

5. **IPFS Storage**
   - Full molecular data uploaded
   - Get content hash: `QmXYZ...`

6. **Python API** → **Plutus Service** (:3001)
   - "Please verify this valid reaction on-chain"
   - Passes IPFS hash + wallet address

7. **Plutus Validator** (:3001) - On-Chain Verification
   ```
   ✓ Build Cardano transaction
   ✓ Attach CIP-68 metadata
   ✓ Include IPFS hash
   ✓ Execute Plutus validator script
   ✓ Submit to Cardano blockchain
   ```
   - Takes 20-60 seconds
   - Costs ~0.5 ADA in fees
   - Creates permanent record

8. **Blockchain Confirmation**
   - Transaction included in block
   - Now ANYONE can verify:
     - Check transaction on CardanoScan
     - Read IPFS hash from metadata
     - Download full data from IPFS
     - Verify it matches blockchain record

9. **Python API** → **Frontend**
   - "Reaction validated! ✓"
   - Show transaction link
   - Display validation certificate

---

## 🎯 Why Two Services?

### Mol-ADT (Off-Chain) Advantages
✅ **Fast**: Millisecond responses
✅ **Detailed**: Rich chemical data and properties
✅ **Free**: No blockchain fees
✅ **Flexible**: Can update algorithms easily
✅ **Complex**: Can run intensive calculations

### Mol-ADT Limitations
❌ **No immutability**: Data can be changed
❌ **Requires trust**: Must trust the service
❌ **No public verification**: Can't prove to others

### Plutus (On-Chain) Advantages
✅ **Immutable**: Data never changes
✅ **Trustless**: No central authority needed
✅ **Verifiable**: Anyone can check validity
✅ **Permanent**: Stored forever on blockchain
✅ **Decentralized**: Survives service outages

### Plutus Limitations
❌ **Slow**: 20-60 second confirmations
❌ **Expensive**: ~0.5 ADA per transaction
❌ **Limited**: Can't do complex calculations
❌ **Rigid**: Hard to change once deployed

---

## 🧠 The Hybrid Strategy

**ChimiaDAO uses BOTH because:**

1. **Mol-ADT does the heavy lifting** (off-chain)
   - Validates 99% of cases quickly
   - Rejects bad submissions before blockchain
   - Calculates detailed properties
   - Saves users money

2. **Plutus provides the proof** (on-chain)
   - Only processes valid reactions
   - Creates permanent record
   - Enables trustless verification
   - Builds scientific reputation

**Analogy**:
- **Mol-ADT** = Laboratory analysis (fast, detailed, private)
- **Plutus** = Peer-reviewed publication (slow, permanent, public)

You need BOTH for credible science!

---

## 📊 Data Flow Comparison

### Without Blockchain (Traditional Science)
```
Chemist → Lab Notebook → Maybe Publish → Hope Others Trust You
```
❌ No verification
❌ Can be falsified
❌ Central authority required

### With ChimiaDAO
```
Chemist → Mol-ADT validates → Plutus records → IPFS stores → Anyone verifies
```
✅ Type-safe validation
✅ Blockchain proof
✅ Decentralized storage
✅ Permanent record

---

## 🔍 Real-World Example

### Scenario: New drug synthesis pathway

1. **Pharmaceutical company** claims: "We discovered synthesis for Drug X"

2. **Without ChimiaDAO**:
   - Trust their paper?
   - Patent office verification? (expensive, slow)
   - Reproducibility crisis? (60% of studies fail to replicate)

3. **With ChimiaDAO**:
   ```
   Step 1: Submit to mol-adt → Validates chemistry in 100ms
   Step 2: Record on blockchain → Immutable proof created
   Step 3: IPFS storage → Full data publicly available
   Step 4: On-chain record → Transaction hash: abc123...
   ```

4. **Any researcher can now**:
   - Check blockchain: "Was this validated?"
   - Download IPFS data: "What exactly was submitted?"
   - Verify mol-adt rules: "Does it still pass?"
   - Trust the chemistry: "Blockchain says valid ✓"

---

## 🚀 Next Steps: Testing Plutus

Now that you understand the architecture, let's test the Plutus service to see:

1. Can it create validator scripts?
2. Can it build transactions?
3. Can it verify reactions on-chain?
4. How does it interact with mol-adt?

Ready to test? Let me know!
