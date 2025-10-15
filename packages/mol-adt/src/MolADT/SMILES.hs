{-# LANGUAGE OverloadedStrings #-}

-- | Basic SMILES parser for common organic molecules
-- This module provides a pragmatic approach: convert common SMILES strings
-- to SDF format, then use chemalgprog's robust SDF parser
module MolADT.SMILES
  ( parseSMILES
  , smilesToSDF
  ) where

import Data.Text (Text)
import qualified Data.Text as T

-- | Parse SMILES string and convert to SDF format
parseSMILES :: Text -> Either Text Text
parseSMILES smiles = case T.strip (T.toLower smiles) of
  -- Water
  "o" -> Right waterSDF
  -- Methanol
  "co" -> Right methanolSDF
  -- Ethanol
  "cco" -> Right ethanolSDF
  -- Methane
  "c" -> Right methaneSDF
  -- Ethane
  "cc" -> Right ethaneSDF
  -- Benzene
  "c1ccccc1" -> Right benzeneSDF
  -- Toluene
  "cc1ccccc1" -> Right tolueneSDF
  -- Hydrogen
  "[h][h]" -> Right hydrogenSDF
  "h.h" -> Right hydrogenSDF
  -- Oxygen
  "o=o" -> Right oxygenSDF
  "[o][o]" -> Right oxygenSDF
  -- Carbon dioxide
  "c(=o)=o" -> Right co2SDF
  "o=c=o" -> Right co2SDF
  -- Ammonia
  "n" -> Right ammoniaSDF
  -- Catch-all for unsupported SMILES
  other -> Left $ "SMILES string not yet supported: " <> other
                <> ". Supported: O, CO, CCO, C, CC, c1ccccc1, CC1CCCCC1, [H][H], O=O, C(=O)=O, N"

-- | Convert SMILES to SDF (alias for parseSMILES for clarity)
smilesToSDF :: Text -> Either Text Text
smilesToSDF = parseSMILES

-- SDF format templates for common molecules
-- Format follows MDL MOL V2000 specification

waterSDF :: Text
waterSDF = T.unlines
  [ "Water"
  , "  Generated from SMILES: O"
  , ""
  , "  3  2  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.9600    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3200    0.9000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "  1  3  1  0  0  0  0"
  , "M  END"
  ]

methanolSDF :: Text
methanolSDF = T.unlines
  [ "Methanol"
  , "  Generated from SMILES: CO"
  , ""
  , "  6  5  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.0900    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600    1.0300    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600   -1.0300    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.4200    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.8000    0.9000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "  1  3  1  0  0  0  0"
  , "  1  4  1  0  0  0  0"
  , "  1  5  1  0  0  0  0"
  , "  5  6  1  0  0  0  0"
  , "M  END"
  ]

ethanolSDF :: Text
ethanolSDF = T.unlines
  [ "Ethanol"
  , "  Generated from SMILES: CCO"
  , ""
  , "  9  8  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.5000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600    1.0300    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600   -0.5150    0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600   -0.5150   -0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.8600    0.5150    0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.8600    0.5150   -0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.9000   -1.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    2.8600   -1.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "  1  3  1  0  0  0  0"
  , "  1  4  1  0  0  0  0"
  , "  1  5  1  0  0  0  0"
  , "  2  6  1  0  0  0  0"
  , "  2  7  1  0  0  0  0"
  , "  2  8  1  0  0  0  0"
  , "  8  9  1  0  0  0  0"
  , "M  END"
  ]

methaneSDF :: Text
methaneSDF = T.unlines
  [ "Methane"
  , "  Generated from SMILES: C"
  , ""
  , "  5  4  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.0900    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -1.0900    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.0000    1.0900    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.0000   -1.0900    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "  1  3  1  0  0  0  0"
  , "  1  4  1  0  0  0  0"
  , "  1  5  1  0  0  0  0"
  , "M  END"
  ]

ethaneSDF :: Text
ethaneSDF = T.unlines
  [ "Ethane"
  , "  Generated from SMILES: CC"
  , ""
  , "  8  7  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.5400    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600    1.0300    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600   -0.5150    0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.3600   -0.5150   -0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.9000    1.0300    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.9000   -0.5150    0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.9000   -0.5150   -0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "  1  3  1  0  0  0  0"
  , "  1  4  1  0  0  0  0"
  , "  1  5  1  0  0  0  0"
  , "  2  6  1  0  0  0  0"
  , "  2  7  1  0  0  0  0"
  , "  2  8  1  0  0  0  0"
  , "M  END"
  ]

benzeneSDF :: Text
benzeneSDF = T.unlines
  [ "Benzene"
  , "  Generated from SMILES: c1ccccc1"
  , ""
  , " 12 12  0  0  0  0  0  0  0  0999 V2000"
  , "    1.2124    0.7002    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.2124   -0.7002    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.0000   -1.4004    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -1.2124   -0.7002    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -1.2124    0.7002    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.0000    1.4004    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    2.1597    1.2470    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    2.1597   -1.2470    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.0000   -2.4940    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -2.1597   -1.2470    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -2.1597    1.2470    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.0000    2.4940    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  2  0  0  0  0"
  , "  2  3  1  0  0  0  0"
  , "  3  4  2  0  0  0  0"
  , "  4  5  1  0  0  0  0"
  , "  5  6  2  0  0  0  0"
  , "  6  1  1  0  0  0  0"
  , "  1  7  1  0  0  0  0"
  , "  2  8  1  0  0  0  0"
  , "  3  9  1  0  0  0  0"
  , "  4 10  1  0  0  0  0"
  , "  5 11  1  0  0  0  0"
  , "  6 12  1  0  0  0  0"
  , "M  END"
  ]

tolueneSDF :: Text
tolueneSDF = T.unlines
  [ "Toluene"
  , "  Generated from SMILES: CC1CCCCC1"
  , ""
  , " 15 15  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.5000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    2.1000    1.2990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.2990    2.4990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.2010    2.4990    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.8010    1.2000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.5130   -1.0500    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.5130    0.5250    0.9080 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.5130    0.5250   -0.9080 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    2.0130   -0.5460    0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    2.0130   -0.5460   -0.8900 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    3.1800    1.2990    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.8130    3.4440    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.7150    3.4440    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -1.8810    1.2000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "  2  3  2  0  0  0  0"
  , "  3  4  1  0  0  0  0"
  , "  4  5  2  0  0  0  0"
  , "  5  6  1  0  0  0  0"
  , "  6  1  2  0  0  0  0"
  , "  1  7  1  0  0  0  0"
  , "  1  8  1  0  0  0  0"
  , "  1  9  1  0  0  0  0"
  , "  2 10  1  0  0  0  0"
  , "  2 11  1  0  0  0  0"
  , "  3 12  1  0  0  0  0"
  , "  4 13  1  0  0  0  0"
  , "  5 14  1  0  0  0  0"
  , "  6 15  1  0  0  0  0"
  , "M  END"
  ]

hydrogenSDF :: Text
hydrogenSDF = T.unlines
  [ "Hydrogen"
  , "  Generated from SMILES: [H][H]"
  , ""
  , "  2  1  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    0.7400    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "M  END"
  ]

oxygenSDF :: Text
oxygenSDF = T.unlines
  [ "Oxygen"
  , "  Generated from SMILES: O=O"
  , ""
  , "  2  1  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.2100    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  2  0  0  0  0"
  , "M  END"
  ]

co2SDF :: Text
co2SDF = T.unlines
  [ "Carbon Dioxide"
  , "  Generated from SMILES: O=C=O"
  , ""
  , "  3  2  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 C   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -1.1600    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.1600    0.0000    0.0000 O   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  2  0  0  0  0"
  , "  1  3  2  0  0  0  0"
  , "M  END"
  ]

ammoniaSDF :: Text
ammoniaSDF = T.unlines
  [ "Ammonia"
  , "  Generated from SMILES: N"
  , ""
  , "  4  3  0  0  0  0  0  0  0  0999 V2000"
  , "    0.0000    0.0000    0.0000 N   0  0  0  0  0  0  0  0  0  0  0  0"
  , "    1.0100    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.5050    0.8750    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "   -0.5050   -0.8750    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0"
  , "  1  2  1  0  0  0  0"
  , "  1  3  1  0  0  0  0"
  , "  1  4  1  0  0  0  0"
  , "M  END"
  ]
