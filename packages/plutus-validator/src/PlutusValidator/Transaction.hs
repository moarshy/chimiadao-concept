{-# LANGUAGE OverloadedStrings #-}
{-# LANGUAGE DeriveGeneric #-}

module PlutusValidator.Transaction where

import Data.Text (Text)
import qualified Data.Text as T
import Data.Time (getCurrentTime, formatTime, defaultTimeLocale)
import Data.Aeson (ToJSON, FromJSON, encode)
import GHC.Generics (Generic)
import qualified Data.Map.Strict as Map
import Data.Scientific (Scientific)
import Crypto.Hash (hash, SHA256(..), Digest)
import Data.Text.Encoding (encodeUtf8, decodeUtf8)
import Data.ByteString.Lazy (toStrict)

import PlutusValidator.Types
import PlutusValidator.CIP68
import PlutusValidator.Validator
import PlutusValidator.Storage
import PlutusValidator.Client

-- UTxO (Unspent Transaction Output) Management

-- UTxO representation (simplified for this phase)
data UTxO = UTxO
  { utxoId :: Text           -- Transaction hash + output index
  , utxoAddress :: Text      -- Address that controls this UTxO
  , utxoAmount :: Integer    -- Amount in Lovelace
  , utxoAssets :: Map.Map Text Integer  -- Native tokens/assets
  , utxoScriptRef :: Maybe Text         -- Reference to validator script
  } deriving (Eq, Show, Generic)

instance ToJSON UTxO
instance FromJSON UTxO

-- Transaction input (references a UTxO)
data TransactionInput = TransactionInput
  { tiUtxoId :: Text         -- UTxO being spent
  , tiWitnessIndex :: Int    -- Index for signature/script witness
  } deriving (Eq, Show, Generic)

instance ToJSON TransactionInput
instance FromJSON TransactionInput

-- Transaction output
data TransactionOutput = TransactionOutput
  { toAddress :: Text         -- Recipient address
  , toAmount :: Integer       -- Amount in Lovelace
  , toAssets :: Map.Map Text Integer   -- Native tokens
  , toMetadata :: Maybe Text  -- Inline metadata/datum
  } deriving (Eq, Show, Generic)

instance ToJSON TransactionOutput
instance FromJSON TransactionOutput

-- Complete transaction structure (unsigned)
data UnsignedTransaction = UnsignedTransaction
  { utInputs :: [TransactionInput]
  , utOutputs :: [TransactionOutput]
  , utMetadata :: Map.Map Text Text     -- CIP-68 metadata
  , utFee :: Integer                    -- Transaction fee
  , utTtl :: Maybe Integer              -- Time-to-live (slot number)
  , utScriptWitnesses :: [Text]         -- Validator scripts required
  , utValidationHash :: Text            -- Hash for verification
  } deriving (Eq, Show, Generic)

instance ToJSON UnsignedTransaction
instance FromJSON UnsignedTransaction

-- UTxO selection result
data UTxOSelection = UTxOSelection
  { usSelectedInputs :: [UTxO]
  , usChangeOutput :: Maybe TransactionOutput
  , usTotalSelected :: Integer
  , usExcess :: Integer
  } deriving (Eq, Show, Generic)

instance ToJSON UTxOSelection
instance FromJSON UTxOSelection

-- Build unsigned transaction with CIP-68 metadata
buildTransaction :: TransactionRequest -> IO (Either [PlutusValidatorError] TransactionResponse)
buildTransaction request = do
  currentTime <- getCurrentTime

  -- Use the reaction data directly from the request
  let reactionData = trReactionData request

  -- Step 1: Generate CIP-68 metadata
  metadata <- generateCIP68Metadata reactionData (trIpfsHash request)

  -- Step 2: Validate chemical reaction using our validator
  validationResult <- simulateOnChainValidation reactionData

  if not (cvrIsValid validationResult)
  then return $ Left $ map (\err -> PlutusValidatorError "VALIDATION_ERROR" err Nothing Nothing) (cvrErrors validationResult)
  else do

    -- Step 3: Select UTxOs for transaction (using wallet address from request)
    utxoSelection <- selectUTxOs (trWalletAddress request) (estimateTransactionCost metadata)

    case utxoSelection of
      Left selectionError -> return $ Left [selectionError]
      Right selection -> do

        -- Step 4: Build the actual transaction
        unsignedTx <- constructUnsignedTransaction
          request
          metadata
          selection
          validationResult

        -- Step 5: Generate transaction response using correct field names
        let response = TransactionResponse
              { tsTransactionCbor = decodeUtf8 $ toStrict $ encode unsignedTx
              , tsMetadata = metadata
              , tsEstimatedFee = utFee unsignedTx
              , tsTransactionId = Just (generateTransactionId unsignedTx)
              , tsErrors = []
              }

        return $ Right response

-- UTxO selection algorithm (simplified)
selectUTxOs :: Text -> Integer -> IO (Either PlutusValidatorError UTxOSelection)
selectUTxOs senderAddress requiredAmount = do
  -- In a real implementation, this would query a Cardano node
  -- For now, simulate available UTxOs
  availableUTxOs <- simulateAvailableUTxOs senderAddress

  let selection = selectUTxOsSimple availableUTxOs requiredAmount
  return $ Right selection

-- Simulate available UTxOs for an address
simulateAvailableUTxOs :: Text -> IO [UTxO]
simulateAvailableUTxOs address = do
  -- Simulate some UTxOs for testing
  return
    [ UTxO
        { utxoId = "tx1#0"
        , utxoAddress = address
        , utxoAmount = 2000000  -- 2 ADA
        , utxoAssets = Map.empty
        , utxoScriptRef = Nothing
        }
    , UTxO
        { utxoId = "tx2#1"
        , utxoAddress = address
        , utxoAmount = 5000000  -- 5 ADA
        , utxoAssets = Map.empty
        , utxoScriptRef = Nothing
        }
    , UTxO
        { utxoId = "tx3#0"
        , utxoAddress = address
        , utxoAmount = 10000000 -- 10 ADA
        , utxoAssets = Map.empty
        , utxoScriptRef = Nothing
        }
    ]

-- Simple UTxO selection strategy (largest first)
selectUTxOsSimple :: [UTxO] -> Integer -> UTxOSelection
selectUTxOsSimple utxos requiredAmount =
  let sortedUTxOs = reverse $ sortUTxOsByAmount utxos
      selected = selectUntilAmount sortedUTxOs requiredAmount []
      totalSelected = sum $ map utxoAmount selected
      excess = totalSelected - requiredAmount

      changeOutput =
        if excess > minUTxOValue
        then Just $ TransactionOutput
               (utxoAddress $ head selected)  -- Return change to sender
               excess
               Map.empty
               Nothing
        else Nothing

  in UTxOSelection
       { usSelectedInputs = selected
       , usChangeOutput = changeOutput
       , usTotalSelected = totalSelected
       , usExcess = excess
       }
  where
    minUTxOValue = 1000000  -- Minimum 1 ADA for UTxO

-- Sort UTxOs by amount (ascending)
sortUTxOsByAmount :: [UTxO] -> [UTxO]
sortUTxOsByAmount [] = []
sortUTxOsByAmount (x:xs) =
  let smaller = sortUTxOsByAmount [y | y <- xs, utxoAmount y <= utxoAmount x]
      larger  = sortUTxOsByAmount [y | y <- xs, utxoAmount y > utxoAmount x]
  in smaller ++ [x] ++ larger

-- Select UTxOs until we have enough for the required amount
selectUntilAmount :: [UTxO] -> Integer -> [UTxO] -> [UTxO]
selectUntilAmount [] _ acc = acc
selectUntilAmount (utxo:rest) required acc =
  let currentTotal = sum $ map utxoAmount acc
  in if currentTotal >= required
     then acc
     else selectUntilAmount rest required (utxo:acc)

-- Construct unsigned transaction from components
constructUnsignedTransaction :: TransactionRequest -> CIP68Metadata -> UTxOSelection -> ChemicalValidationResult -> IO UnsignedTransaction
constructUnsignedTransaction request metadata selection validationResult = do
  let inputs = map utxoToInput (usSelectedInputs selection)

      -- Primary output to recipient (for now, send back to wallet address)
      primaryOutput = TransactionOutput
        { toAddress = trWalletAddress request
        , toAmount = 1000000  -- 1 ADA placeholder
        , toAssets = Map.empty
        , toMetadata = Nothing
        }

      -- Change output if needed
      outputs = case usChangeOutput selection of
        Nothing -> [primaryOutput]
        Just changeOutput -> [primaryOutput, changeOutput]

      -- CIP-68 metadata as transaction metadata
      txMetadata = Map.fromList
        [ ("100868", T.pack $ show metadata)  -- CIP-68 label for chemical data
        , ("validation", cvrValidationHash validationResult)
        ]

      fee = calculateTransactionFee inputs outputs txMetadata

      -- Generate TTL (time-to-live) - 2 hours from now in slots
      ttl = Just 7200  -- Simplified: 7200 slots ~ 2 hours

      scripts = [validatorScriptHash]  -- Reference to our validator

      txHash = generateTransactionHash inputs outputs txMetadata fee

  return UnsignedTransaction
    { utInputs = inputs
    , utOutputs = outputs
    , utMetadata = txMetadata
    , utFee = fee
    , utTtl = ttl
    , utScriptWitnesses = scripts
    , utValidationHash = txHash
    }

-- Convert UTxO to transaction input
utxoToInput :: UTxO -> TransactionInput
utxoToInput utxo = TransactionInput
  { tiUtxoId = utxoId utxo
  , tiWitnessIndex = 0  -- Simplified
  }

-- Calculate transaction fee based on size and complexity
calculateTransactionFee :: [TransactionInput] -> [TransactionOutput] -> Map.Map Text Text -> Integer
calculateTransactionFee inputs outputs metadata =
  let baseFee = 155381  -- Minimum fee in Lovelace
      inputFee = fromIntegral (length inputs) * 34482
      outputFee = fromIntegral (length outputs) * 33798
      metadataFee = fromIntegral (Map.size metadata) * 10000
      scriptFee = 50000  -- Additional fee for script execution
  in baseFee + inputFee + outputFee + metadataFee + scriptFee

-- Estimate transaction cost including fee and minimum outputs
estimateTransactionCost :: CIP68Metadata -> Integer
estimateTransactionCost metadata =
  let estimatedFee = 500000  -- Estimated 0.5 ADA for complex transaction
      metadataSize = calculateMetadataSize metadata
      metadataCost = fromIntegral metadataSize * 100  -- Cost per byte
  in estimatedFee + metadataCost

-- Generate transaction ID from unsigned transaction
generateTransactionId :: UnsignedTransaction -> Text
generateTransactionId unsignedTx =
  let txData = T.pack $ show unsignedTx
      hashBytes = hash (encodeUtf8 txData) :: Digest SHA256
  in T.pack $ show hashBytes

-- Generate transaction hash for verification
generateTransactionHash :: [TransactionInput] -> [TransactionOutput] -> Map.Map Text Text -> Integer -> Text
generateTransactionHash inputs outputs metadata fee =
  let inputData = T.intercalate "," $ map (tiUtxoId) inputs
      outputData = T.intercalate "," $ map (\out -> toAddress out <> T.pack (show (toAmount out))) outputs
      metadataData = T.intercalate "," $ Map.elems metadata
      combinedData = inputData <> outputData <> metadataData <> T.pack (show fee)
      hashBytes = hash (encodeUtf8 combinedData) :: Digest SHA256
  in T.pack $ show hashBytes

-- Estimate transaction size in bytes
estimateTransactionSize :: UnsignedTransaction -> Int
estimateTransactionSize unsignedTx =
  let inputSize = length (utInputs unsignedTx) * 150  -- Approx bytes per input
      outputSize = length (utOutputs unsignedTx) * 100  -- Approx bytes per output
      metadataSize = Map.foldr (\v acc -> acc + T.length v) 0 (utMetadata unsignedTx)
      scriptSize = length (utScriptWitnesses unsignedTx) * 500  -- Script witness size
      baseSize = 200  -- Base transaction structure
  in baseSize + inputSize + outputSize + metadataSize + scriptSize

-- Estimate transaction fee (public interface)
estimateTransactionFee :: TransactionRequest -> IO Integer
estimateTransactionFee request = do
  let reactionData = trReactionData request
  metadata <- generateCIP68Metadata reactionData (trIpfsHash request)
  return $ estimateTransactionCost metadata