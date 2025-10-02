{-# LANGUAGE DeriveGeneric #-}
{-# LANGUAGE DeriveAnyClass #-}
{-# LANGUAGE OverloadedStrings #-}

module MolADT.Types where

import Data.Aeson
import Data.Text (Text)
import qualified Data.Text as T
import Data.Scientific (Scientific)
import Data.Map.Strict (Map)
import qualified Data.Map.Strict as Map
import Data.Set (Set)
import qualified Data.Set as Set
import GHC.Generics

-- Re-export core types from chemalgprog library
import Chem.Molecule (Molecule(..), Atom(..), AtomicSymbol(..), ElementAttributes(..), Coordinate(..), Shells)
-- Coordinate field access will be done with pattern matching
import Chem.Dietz (AtomId(..), Edge(..), BondingSystem(..), mkEdge)
import Chem.Validate (ValidationError(..), ValidationWarning(..), validateMolecule)
import Reaction (Reaction(..), Condition(..))
import qualified LogPModel as LM
import SampleMolecules (water, hydrogen, methane)

-- API Service Types for HTTP endpoints

-- API Request/Response Types
data ValidationRequest = ValidationRequest
  { sdfContent :: Maybe Text  -- SDF file content for parsing
  , smiles :: Maybe Text      -- SMILES string (future extension)
  , options :: ValidationOptions
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

data ValidationOptions = ValidationOptions
  { includeProperties :: Bool
  , validateStructure :: Bool
  , calculateDescriptors :: Bool
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

data ValidationResponse = ValidationResponse
  { isValid :: Bool
  , molecule :: Maybe MoleculeInfo
  , properties :: Maybe MolecularProperties
  , errors :: [MolADTError]
  , warnings :: [MolADTWarning]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Wrapper for Molecule with additional metadata
data MoleculeInfo = MoleculeInfo
  { moleculeData :: Molecule
  , moleculeId :: Text
  , atomCount :: Int
  , bondCount :: Int
  , systemCount :: Int
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Error types for API responses
data MolADTError = MolADTError
  { errorCode :: Text
  , errorMessage :: Text
  , atomContext :: Maybe Int
  , context :: Maybe Text
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

data MolADTWarning = MolADTWarning
  { warningCode :: Text
  , warningMessage :: Text
  , warningContext :: Maybe Text
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Molecular Properties using chemalgprog's MolecularDescriptor
data MolecularProperties = MolecularProperties
  { molecularWeight :: Maybe Scientific
  , logP :: Maybe Scientific
  , polarAtomCount :: Maybe Int
  , surfaceArea :: Maybe Scientific
  , bondOrderSum :: Maybe Scientific
  , heavyAtomCount :: Maybe Int
  , halogenCount :: Maybe Int
  , aromaticRings :: Maybe Int
  , rotableBonds :: Maybe Int
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Property Calculation Request/Response
data PropertyRequest = PropertyRequest
  { targetMolecule :: Molecule
  , requestedProperties :: [PropertyType]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

data PropertyType
  = MolecularWeight
  | LogP
  | PolarAtomCount
  | SurfaceArea
  | BondOrderSum
  | HeavyAtomCount
  | HalogenCount
  | AromaticRings
  | RotableBonds
  deriving (Eq, Show, Generic, ToJSON, FromJSON)

data PropertyResponse = PropertyResponse
  { responseMoleculeId :: Text
  , calculatedProperties :: MolecularProperties
  , calculationTime :: Scientific
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Reaction Analysis extending chemalgprog Reaction
data ReactionAnalysisRequest = ReactionAnalysisRequest
  { reaction :: Reaction
  , analysisType :: AnalysisType
  } deriving (Generic, ToJSON, FromJSON)

data AnalysisType
  = StoichiometryCheck
  | AtomBalance
  | ThermodynamicFeasibility
  | MechanismHints
  deriving (Eq, Show, Generic, ToJSON, FromJSON)

data ReactionAnalysisResponse = ReactionAnalysisResponse
  { reactionResponseId :: Text
  , isBalanced :: Bool
  , atomConservation :: Map Text Int
  , feasibilityScore :: Maybe Scientific
  , mechanismHints :: [Text]
  , analysisErrors :: [MolADTError]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Health Check
data HealthStatus = HealthStatus
  { status :: Text
  , timestamp :: Text
  , version :: Text
  , dependencies :: Map Text Text
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Default instances
defaultValidationOptions :: ValidationOptions
defaultValidationOptions = ValidationOptions
  { includeProperties = True
  , validateStructure = True
  , calculateDescriptors = True
  }

-- Conversion functions from chemalgprog types to our API types

-- Convert chemalgprog ValidationError to our API error type
fromChemalgprogError :: ValidationError -> MolADTError
fromChemalgprogError err = MolADTError
  { errorCode = "VALIDATION_ERROR"
  , errorMessage = T.pack (show err)  -- Simplified conversion
  , atomContext = Nothing
  , context = Nothing
  }

-- Convert chemalgprog ValidationWarning to our API warning type
fromChemalgprogWarning :: ValidationWarning -> MolADTWarning
fromChemalgprogWarning warn = MolADTWarning
  { warningCode = "VALIDATION_WARNING"
  , warningMessage = T.pack (show warn)
  , warningContext = Nothing
  }

-- Create MoleculeInfo from chemalgprog Molecule
createMoleculeInfo :: Molecule -> Text -> MoleculeInfo
createMoleculeInfo mol molId = MoleculeInfo
  { moleculeData = mol
  , moleculeId = molId
  , atomCount = Map.size (atoms mol)
  , bondCount = Set.size (localBonds mol)
  , systemCount = length (systems mol)
  }

-- Convert molecule to our Properties type (simplified)
fromMolecule :: Molecule -> MolecularProperties
fromMolecule mol = MolecularProperties
  { molecularWeight = Just (fromIntegral (length (Map.keys (atoms mol)) * 12))  -- Simplified
  , logP = Nothing  -- Will be calculated separately using LogPModel
  , polarAtomCount = Just 0  -- Simplified
  , surfaceArea = Just 0.0   -- Simplified
  , bondOrderSum = Just 0.0  -- Simplified
  , heavyAtomCount = Just (fromIntegral . length . filter isHeavyAtom . Map.elems $ atoms mol)
  , halogenCount = Just (fromIntegral . length . filter isHalogen . Map.elems $ atoms mol)
  , aromaticRings = Nothing  -- Could be calculated from systems
  , rotableBonds = Just 0    -- Simplified
  }
  where
    isHeavyAtom atom = case symbol (attributes atom) of
      H -> False
      _ -> True

    isHalogen atom = case symbol (attributes atom) of
      F -> True
      Cl -> True
      Br -> True
      I -> True
      _ -> False

-- JSON instances for chemalgprog types

instance ToJSON Molecule where
  toJSON mol = object
    [ "atoms" .= map atomToJSON (Map.elems (atoms mol))
    , "localBonds" .= T.pack (show (localBonds mol))  -- Simplified - convert Set to String
    , "systems" .= T.pack (show (systems mol))         -- Simplified
    ]
    where
      atomToJSON atom = object
        [ "atomID" .= show (atomID atom)
        , "symbol" .= show (symbol (attributes atom))
        , "coordinate" .= coordinateToJSON (coordinate atom)
        , "shells" .= T.pack (show (shells atom))
        , "formalCharge" .= formalCharge atom
        ]

      coordinateToJSON (Coordinate x y z) = object
        [ "x" .= show x
        , "y" .= show y
        , "z" .= show z
        ]

instance FromJSON Molecule where
  parseJSON = withObject "Molecule" $ \o -> do
    -- Simplified parsing - return empty molecule for now
    -- Real implementation would need proper type conversion from chemalgprog
    return $ water  -- Use sample molecule as placeholder

instance ToJSON AtomicSymbol where
  toJSON H = String "H"
  toJSON C = String "C"
  toJSON N = String "N"
  toJSON O = String "O"
  toJSON F = String "F"
  toJSON Cl = String "Cl"
  toJSON Br = String "Br"
  toJSON I = String "I"
  toJSON S = String "S"
  toJSON P = String "P"
  toJSON symbol = String (T.pack (show symbol))

instance FromJSON AtomicSymbol where
  parseJSON = withText "AtomicSymbol" $ \t -> case t of
    "H" -> return H
    "C" -> return C
    "N" -> return N
    "O" -> return O
    "F" -> return F
    "Cl" -> return Cl
    "Br" -> return Br
    "I" -> return I
    "S" -> return S
    "P" -> return P
    _ -> fail $ "Unknown atomic symbol: " ++ T.unpack t

instance ToJSON Reaction where
  toJSON reaction = object
    [ "reactants" .= reactants reaction
    , "products" .= products reaction
    , "conditions" .= conditions reaction
    , "rate" .= rate reaction
    ]

instance FromJSON Reaction where
  parseJSON = withObject "Reaction" $ \o -> do
    r <- o .: "reactants"
    p <- o .: "products"
    c <- o .: "conditions"
    rateVal <- o .: "rate"
    return $ Reaction r p c rateVal

instance ToJSON Condition where
  toJSON (TempCondition temp) = object ["type" .= ("temperature" :: Text), "value" .= temp]
  toJSON (PressureCondition press) = object ["type" .= ("pressure" :: Text), "value" .= press]

instance FromJSON Condition where
  parseJSON = withObject "Condition" $ \o -> do
    condType <- o .: "type"
    value <- o .: "value"
    case (condType :: Text) of
      "temperature" -> return $ TempCondition value
      "pressure" -> return $ PressureCondition value
      _ -> fail "Unknown condition type"