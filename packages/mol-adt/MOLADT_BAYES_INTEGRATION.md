# MolADT-Bayes Integration

This document explains how ChimiaDAO integrates with the [MolADT-Bayes](https://github.com/oliverjgoldstein/MolADT-Bayes) repository for type-safe molecular representation and validation.

## Overview

MolADT-Bayes is a Haskell library that provides formal molecular representation using algebraic data types (ADTs). It's essential for ChimiaDAO's molecular validation functionality through the `chemalgprog` package.

## Integration Architecture

```
ChimiaDAO mol-adt Service
├── src/MolADT/*.hs (our implementation)
├── vendor/MolADT-Bayes/ (local dependency)
│   └── chemalgprog package
└── cabal.project (references vendor dependency)
```

## Why Local Vendor Approach

### Original Problem
- External Git dependency: `https://github.com/oliverjgoldstein/MolADT-Bayes`
- Build system mismatch: MolADT-Bayes uses Stack, our project uses Cabal
- **Case sensitivity bug**: File `benzenePretty.hs` vs module `BenzenePretty`
- Error: `Could not find module: BenzenePretty`

### Solution: Local Vendor Copy
1. **Clone locally**: `packages/mol-adt/vendor/MolADT-Bayes/`
2. **Fix case sensitivity**: Rename `benzenePretty.hs` → `BenzenePretty.hs`
3. **Local package reference**: Update `cabal.project` to use vendor directory
4. **Docker compatibility**: Include vendor in Docker build context

## File Structure

```
packages/mol-adt/
├── cabal.project          # References vendor/MolADT-Bayes
├── mol-adt.cabal         # Includes chemalgprog dependency
├── vendor/
│   └── MolADT-Bayes/     # Local copy with fixes
│       ├── chemalgprog.cabal
│       └── src/
│           ├── BenzenePretty.hs  # ✅ Fixed: uppercase B
│           ├── Benzene.hs
│           └── other modules...
├── src/MolADT/           # Our service implementation
└── Dockerfile            # Copies vendor before cabal update
```

## Configuration Files

### packages/mol-adt/cabal.project
```cabal
packages: .
         vendor/MolADT-Bayes

-- Allow newer versions of dependencies
allow-newer:
    *:base,
    *:bytestring,
    *:text
```

### packages/mol-adt/mol-adt.cabal
```cabal
library
    build-depends: base >= 4.13 && < 4.21,
                   -- ... other deps ...
                   chemalgprog  -- ✅ Restored: was temporarily disabled
```

### packages/mol-adt/Dockerfile
```dockerfile
# Copy vendor dependencies BEFORE cabal update
COPY cabal.project ./
COPY mol-adt.cabal ./
COPY vendor/ ./vendor/        # ✅ Critical: must be before cabal update

RUN cabal update             # Now finds vendor/MolADT-Bayes
```

## Key Molecular Validation Modules

From MolADT-Bayes `chemalgprog` package:
- **`BenzenePretty`**: Pretty printing for benzene molecular structures
- **`Benzene`**: Core benzene molecule ADT definitions
- **`Chem.Validate`**: Molecular structure validation
- **`Chem.Parser`**: SMILES/molecular notation parsing

## Development Workflow

### Local Development
```bash
cd packages/mol-adt
cabal build mol-adt-service    # Uses vendor dependency
```

### Docker Development
```bash
docker compose build mol-adt   # Includes vendor in build context
docker compose up mol-adt      # Service runs with molecular validation
```

### Testing Molecular Validation
```bash
# Local test
cabal test

# Integration test via API
curl http://localhost:3002/validate -d '{"smiles": "C1=CC=CC=C1"}'  # benzene
```

## Maintenance

### Updating MolADT-Bayes
```bash
cd packages/mol-adt/vendor/MolADT-Bayes
git pull origin main
# Re-apply case sensitivity fix if needed:
mv src/benzenePretty.hs src/BenzenePretty.hs
```

### Verifying the Fix
```bash
# Check filename case
ls -la vendor/MolADT-Bayes/src/ | grep -i benzene
# Should show: BenzenePretty.hs (uppercase B)

# Test build
cabal build --dry-run
# Should show no "Could not find module: BenzenePretty" error
```

## Integration Points

### ChimiaDAO Service Usage
```haskell
-- In src/MolADT/Validation.hs
import BenzenePretty      -- From chemalgprog package
import Benzene           -- Core benzene ADT
import Chem.Validate     -- Molecular validation logic

validateMolecule :: SMILES -> Either ValidationError MolecularADT
validateMolecule smiles = do
  parsed <- parseSMILES smiles
  validated <- validateStructure parsed
  return $ toMolecularADT validated
```

### API Endpoints
- `POST /validate`: Validate SMILES notation using chemalgprog
- `POST /properties`: Calculate molecular properties
- `POST /reactions`: Analyze reaction stoichiometry

## Academic Foundation

This integration implements concepts from:
- **arXiv:2501.13633**: "Representation of Molecules via Algebraic Data Types"
- **Type-safe chemistry**: Compile-time molecular structure validation
- **Formal verification**: On-chain verifiable chemistry via Plutus integration

## Benefits

1. **Type Safety**: Molecular structures validated at compile-time
2. **Formal Methods**: Mathematical foundation for chemical reactions
3. **Blockchain Integration**: Enables on-chain chemistry verification
4. **Reproducible Science**: Deterministic molecular representations
5. **DeSci Platform**: Decentralized science infrastructure

## Troubleshooting

### Common Issues

**"Could not find module: BenzenePretty"**
- Ensure `vendor/MolADT-Bayes/src/BenzenePretty.hs` has uppercase 'B'
- Check `cabal.project` includes `vendor/MolADT-Bayes`

**Docker build fails with vendor directory not found**
- Verify Dockerfile copies vendor before `cabal update`
- Check `.dockerignore` doesn't exclude vendor directory

**Dependency conflicts**
- Use `allow-newer` in cabal.project for version flexibility
- Check MolADT-Bayes uses compatible GHC version

### Debug Commands
```bash
# Check vendor structure
find vendor/MolADT-Bayes -name "*.hs" | head -10

# Test cabal configuration
cabal configure --dry-run

# Verify Docker build context
docker compose build --no-cache mol-adt 2>&1 | grep vendor
```