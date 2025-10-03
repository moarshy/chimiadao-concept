{-# LANGUAGE DeriveGeneric #-}
{-# LANGUAGE DeriveAnyClass #-}
{-# LANGUAGE OverloadedStrings #-}

module PlutusValidator.Types where

import Data.Aeson
import Data.Text (Text)
import qualified Data.Text as T
import Data.Scientific (Scientific)
import Data.Map.Strict (Map)
import qualified Data.Map.Strict as Map
import Data.ByteString (ByteString)
import Data.Time (UTCTime)
import GHC.Generics

-- API Request/Response Types

-- Transaction building request
data TransactionRequest = TransactionRequest
  { trMolAdtValidationId :: Text  -- ID of validated chemical data from mol-adt
  , trReactionData :: ReactionData
  , trIpfsHash :: Maybe Text  -- Optional IPFS hash for detailed data
  , trWalletAddress :: Text  -- Address for transaction building
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Chemical reaction data (simplified from mol-adt response)
data ReactionData = ReactionData
  { rdReactionId :: Text
  , rdReactants :: [ChemicalCompound]
  , rdProducts :: [ChemicalCompound]
  , rdConditions :: [ReactionCondition]
  , rdIsBalanced :: Bool
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Chemical compound
data ChemicalCompound = ChemicalCompound
  { ccName :: Text
  , ccFormula :: Text
  , ccSmiles :: Maybe Text
  , ccStoichiometry :: Scientific
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Reaction conditions
data ReactionCondition = ReactionCondition
  { rcType :: Text  -- "temperature", "pressure", "catalyst", etc.
  , rcValue :: Text
  , rcUnit :: Maybe Text
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Transaction building response
data TransactionResponse = TransactionResponse
  { tsTransactionCbor :: Text  -- CBOR-encoded unsigned transaction
  , tsMetadata :: CIP68Metadata
  , tsEstimatedFee :: Integer  -- Lovelace
  , tsTransactionId :: Maybe Text  -- Will be set after signing
  , tsErrors :: [PlutusValidatorError]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- CIP-68 Metadata for chemical data
data CIP68Metadata = CIP68Metadata
  { cip68Version :: Text
  , cip68ChemicalData :: ChemicalMetadata
  , cip68IpfsHash :: Maybe Text
  , cip68Timestamp :: UTCTime
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Chemical metadata for blockchain storage
data ChemicalMetadata = ChemicalMetadata
  { cmReactionId :: Text
  , cmReactionHash :: Text  -- Hash of complete reaction data
  , cmSummary :: Text  -- Brief description
  , cmProperties :: Map Text Text  -- Key-value properties
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Query request for existing transactions
data TransactionQueryRequest = TransactionQueryRequest
  { tqTransactionId :: Text
  , tqIncludeMetadata :: Bool
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Query response
data TransactionQueryResponse = TransactionQueryResponse
  { tqrTransactionId :: Text
  , tqrMetadata :: Maybe CIP68Metadata
  , tqrValidationResult :: ValidationResult
  , tqrBlockInfo :: Maybe BlockInfo
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Validation result
data ValidationResult = ValidationResult
  { vrIsValid :: Bool
  , vrValidationDate :: UTCTime
  , vrValidatorVersion :: Text
  , vrErrors :: [PlutusValidatorError]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Block information
data BlockInfo = BlockInfo
  { biBlockHash :: Text
  , biBlockNumber :: Integer
  , biSlotNumber :: Integer
  , biEpoch :: Integer
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Health check response
data HealthStatus = HealthStatus
  { status :: Text
  , timestamp :: Text
  , version :: Text
  , dependencies :: Map Text Text
  , molAdtConnection :: ConnectionStatus
  , cardanoConnection :: ConnectionStatus
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Connection status
data ConnectionStatus = ConnectionStatus
  { csStatus :: Text  -- "connected", "disconnected", "error"
  , csLastCheck :: UTCTime
  , csResponseTime :: Maybe Double  -- milliseconds
  , csError :: Maybe Text
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Error types
data PlutusValidatorError = PlutusValidatorError
  { pveErrorCode :: Text
  , pveMessage :: Text
  , pveDetails :: Maybe Text
  , pveField :: Maybe Text
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Metadata validation request
data MetadataValidationRequest = MetadataValidationRequest
  { mvrMetadata :: CIP68Metadata
  , mvrCheckCIP68Compliance :: Bool
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- Metadata validation response
data MetadataValidationResponse = MetadataValidationResponse
  { mvrIsValid :: Bool
  , mvrCompliance :: CIP68Compliance
  , mvrEstimatedSize :: Integer  -- bytes
  , mvrErrors :: [PlutusValidatorError]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- CIP-68 compliance check
data CIP68Compliance = CIP68Compliance
  { c68FormatCompliant :: Bool
  , c68SizeCompliant :: Bool
  , c68FieldsPresent :: [Text]
  , c68MissingFields :: [Text]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)

-- mol-adt integration types
data MolAdtValidationResponse = MolAdtValidationResponse
  { mavrIsValid :: Bool
  , mavrMolecule :: Maybe Value  -- Generic JSON from mol-adt
  , mavrProperties :: Maybe Value
  , mavrErrors :: [Value]
  } deriving (Eq, Show, Generic, ToJSON, FromJSON)