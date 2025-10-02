{-# LANGUAGE OverloadedStrings #-}

module MolADT.Validation where

-- Import chemalgprog validation
import Chem.Molecule (Molecule)
import Chem.Validate (validateMolecule)

-- Import our types
import MolADT.Types (MolADTError, MolADTWarning, ValidationOptions(..), fromChemalgprogError, fromChemalgprogWarning)

-- Main validation function using chemalgprog's validator
validateMolecularStructure :: Molecule -> ValidationOptions -> ([MolADTError], [MolADTWarning])
validateMolecularStructure mol options =
  if validateStructure options
    then case validateMolecule mol of
      Left errors -> (map fromChemalgprogError errors, [])
      Right (_, warnings) -> ([], map fromChemalgprogWarning warnings)
    else ([], [])