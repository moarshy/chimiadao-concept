{-# LANGUAGE OverloadedStrings #-}

module MolADT.Properties where

-- Import chemalgprog property calculation
import Chem.Molecule (Molecule)

-- Import our types
import MolADT.Types (MolecularProperties(..), fromMolecule)

-- Calculate molecular properties using chemalgprog
calculateProperties :: Molecule -> IO MolecularProperties
calculateProperties mol = do
  let baseProperties = fromMolecule mol

  -- Try to calculate LogP using the probabilistic model (simplified for now)
  -- logPResult <- try (logPPrediction descriptor) :: IO (Either IOException Scientific)

  return baseProperties { logP = Nothing }  -- Simplified - no LogP calculation yet