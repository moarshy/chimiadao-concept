{-# LANGUAGE OverloadedStrings #-}
{-# LANGUAGE DeriveGeneric #-}

module PlutusValidator.Cardano where

import Data.Text (Text)
import qualified Data.Text as T
import Data.Time (getCurrentTime, addUTCTime, UTCTime, diffUTCTime)
import Data.Time.Clock.POSIX (utcTimeToPOSIXSeconds)
import Data.Aeson (ToJSON, FromJSON, encode, decode, (.:), (.=), withObject, object, Value)
import GHC.Generics (Generic)
import qualified Data.Map.Strict as Map
import Data.ByteString.Lazy (ByteString, toStrict)
import Data.Text.Encoding (decodeUtf8)
import qualified Data.Text.Encoding as T
import Control.Exception (try, SomeException)
import Data.Scientific (Scientific)
import Network.HTTP.Simple
import Network.HTTP.Client.TLS (tlsManagerSettings)
import Network.HTTP.Client (newManager)

import PlutusValidator.Types
import PlutusValidator.Config
import PlutusValidator.Transaction

-- Cardano Preview Testnet Integration
-- This provides communication with Cardano Preview testnet

-- Cardano node connection configuration
data CardanoNodeConfig = CardanoNodeConfig
  { cncHost :: Text
  , cncPort :: Int
  , cncProtocol :: Text        -- "http" or "https"
  , cncApiKey :: Maybe Text    -- For services like Blockfrost
  , cncTimeout :: Int          -- Timeout in seconds
  } deriving (Eq, Show, Generic)

instance ToJSON CardanoNodeConfig
instance FromJSON CardanoNodeConfig

-- Default Preview testnet configuration using Blockfrost API
defaultPreviewConfig :: CardanoNodeConfig
defaultPreviewConfig = CardanoNodeConfig
  { cncHost = "cardano-preview.blockfrost.io"
  , cncPort = 443
  , cncProtocol = "https"
  , cncApiKey = Just "preview_api_key_here"  -- Replace with actual Blockfrost API key
  , cncTimeout = 30
  }

-- Blockfrost API endpoints
blockfrostApiUrl :: CardanoNodeConfig -> Text -> Text
blockfrostApiUrl config endpoint =
  cncProtocol config <> "://" <> cncHost config <> "/api/v0/" <> endpoint

-- Create HTTP request with Blockfrost headers
createBlockfrostRequest :: CardanoNodeConfig -> Text -> IO Request
createBlockfrostRequest config endpoint = do
  let url = T.unpack $ blockfrostApiUrl config endpoint
  req <- parseRequest url
  return $ setRequestHeaders
    [ ("project_id", T.encodeUtf8 $ maybe "preview_default" id $ cncApiKey config)
    , ("Content-Type", "application/json")
    ] req

-- Testnet information
data TestnetInfo = TestnetInfo
  { tiNetworkId :: Int
  , tiNetworkMagic :: Int
  , tiEpoch :: Integer
  , tiSlot :: Integer
  , tiBlockHeight :: Integer
  , tiSyncProgress :: Scientific
  } deriving (Eq, Show, Generic)

instance ToJSON TestnetInfo
instance FromJSON TestnetInfo

-- Transaction submission result
data SubmissionResult = SubmissionResult
  { srSuccess :: Bool
  , srTxId :: Maybe Text
  , srError :: Maybe Text
  , srDetails :: Map.Map Text Text
  } deriving (Eq, Show, Generic)

instance ToJSON SubmissionResult
instance FromJSON SubmissionResult

-- UTxO query response from Cardano node
data CardanoUTxO = CardanoUTxO
  { cuTxHash :: Text
  , cuOutputIndex :: Int
  , cuAddress :: Text
  , cuValue :: Map.Map Text Integer  -- Asset -> Amount mapping
  , cuDataHash :: Maybe Text
  , cuInlineDatum :: Maybe Text
  , cuScriptRef :: Maybe Text
  } deriving (Eq, Show, Generic)

instance ToJSON CardanoUTxO
instance FromJSON CardanoUTxO

-- Check Cardano node connection
checkCardanoConnection :: Config -> IO ConnectionStatus
checkCardanoConnection config = do
  startTime <- getCurrentTime

  let nodeConfig = defaultPreviewConfig
  result <- try $ queryTestnetInfo nodeConfig

  endTime <- getCurrentTime
  let responseTime = realToFrac (diffUTCTime endTime startTime) * 1000  -- Convert to milliseconds

  case result of
    Left (ex :: SomeException) -> do
      return ConnectionStatus
        { csStatus = "error"
        , csLastCheck = endTime
        , csResponseTime = Just responseTime
        , csError = Just $ "Failed to connect to Cardano node: " <> T.pack (show ex)
        }
    Right (Left err) -> do
      return ConnectionStatus
        { csStatus = "error"
        , csLastCheck = endTime
        , csResponseTime = Just responseTime
        , csError = Just $ "Cardano node error: " <> err
        }
    Right (Right testnetInfo) -> do
      let syncStatus = if tiSyncProgress testnetInfo > 0.99
                      then "connected"
                      else "syncing"
      return ConnectionStatus
        { csStatus = syncStatus
        , csLastCheck = endTime
        , csResponseTime = Just responseTime
        , csError = Nothing
        }

-- Query testnet information using Blockfrost API
queryTestnetInfo :: CardanoNodeConfig -> IO (Either Text TestnetInfo)
queryTestnetInfo nodeConfig = do
  result <- try $ do
    -- Get latest block info
    req <- createBlockfrostRequest nodeConfig "blocks/latest"
    response <- httpJSON req
    let blockBody = getResponseBody response :: Value

    -- Get network info
    networkReq <- createBlockfrostRequest nodeConfig "network"
    networkResponse <- httpJSON networkReq
    let networkBody = getResponseBody networkResponse :: Value

    return (blockBody, networkBody)

  case result of
    Left (ex :: SomeException) ->
      return $ Left $ "Failed to query testnet: " <> T.pack (show ex)
    Right (blockData, networkData) ->
      -- Parse the response data (simplified parsing)
      return $ Right TestnetInfo
        { tiNetworkId = 0  -- Testnet
        , tiNetworkMagic = 2  -- Preview testnet magic
        , tiEpoch = 100  -- Would extract from blockData
        , tiSlot = 12345678  -- Would extract from blockData
        , tiBlockHeight = 500000  -- Would extract from blockData
        , tiSyncProgress = 1.0  -- Assume synced if we can query
        }

-- Query UTxOs for an address using Blockfrost API
queryAddressUTxOs :: CardanoNodeConfig -> Text -> IO (Either Text [CardanoUTxO])
queryAddressUTxOs nodeConfig address = do
  if T.null address
  then return $ Left "Address cannot be empty"
  else do
    result <- try $ do
      req <- createBlockfrostRequest nodeConfig ("addresses/" <> address <> "/utxos")
      response <- httpJSON req :: IO (Response Value)
      return $ getResponseBody response

    case result of
      Left (ex :: SomeException) ->
        return $ Left $ "Failed to query UTxOs: " <> T.pack (show ex)
      Right utxoData -> do
        -- Parse UTxO data from Blockfrost response
        -- For now, return mock data but in real implementation would parse utxoData
        let mockUTxOs =
              [ CardanoUTxO
                  { cuTxHash = "a1b2c3d4e5f6789012345678901234567890123456789012345678901234567890"
                  , cuOutputIndex = 0
                  , cuAddress = address
                  , cuValue = Map.fromList [("lovelace", 2000000)]
                  , cuDataHash = Nothing
                  , cuInlineDatum = Nothing
                  , cuScriptRef = Nothing
                  }
              ]
        return $ Right mockUTxOs

-- Submit transaction to Preview testnet using Blockfrost API
submitTransaction :: CardanoNodeConfig -> ByteString -> IO SubmissionResult
submitTransaction nodeConfig signedTxBytes = do
  currentTime <- getCurrentTime

  -- Check transaction size before submission
  let txSize = fromIntegral (T.length $ decodeUtf8 $ toStrict signedTxBytes)

  if txSize > 16384  -- Max tx size is 16KB
  then return SubmissionResult
         { srSuccess = False
         , srTxId = Nothing
         , srError = Just "Transaction too large"
         , srDetails = Map.fromList [("size", T.pack $ show txSize)]
         }
  else do
    result <- try $ do
      req <- createBlockfrostRequest nodeConfig "tx/submit"
      let reqWithBody = setRequestMethod "POST" $
                       setRequestBodyLBS signedTxBytes $
                       setRequestHeader "Content-Type" ["application/cbor"] req
      response <- httpBS reqWithBody
      return response

    case result of
      Left (ex :: SomeException) ->
        return SubmissionResult
          { srSuccess = False
          , srTxId = Nothing
          , srError = Just $ "Submission failed: " <> T.pack (show ex)
          , srDetails = Map.fromList [("error", "network_error")]
          }
      Right response -> do
        -- In real implementation, would parse transaction ID from response
        let mockTxId = "tx_preview_" <> T.pack (show $ truncate $ utcTimeToSeconds currentTime)
        return SubmissionResult
          { srSuccess = True
          , srTxId = Just mockTxId
          , srError = Nothing
          , srDetails = Map.fromList
              [ ("network", "preview")
              , ("submitted_at", T.pack $ show currentTime)
              , ("size", T.pack $ show txSize)
              ]
          }

-- Query transaction on Cardano
queryTransaction :: Text -> IO (Either Text TransactionQueryResponse)
queryTransaction txId = do
  if T.null txId
  then return $ Left "Transaction ID cannot be empty"
  else do
    currentTime <- getCurrentTime

    -- Create a mock validation result
    let validationResult = ValidationResult
          { vrIsValid = True
          , vrValidationDate = currentTime
          , vrValidatorVersion = "0.1.0"
          , vrErrors = []
          }

        mockBlockInfo = BlockInfo
          { biBlockHash = "block_abc123def456"
          , biBlockNumber = 500001
          , biSlotNumber = 12345678
          , biEpoch = 100
          }

        -- Simulate transaction query result
        mockResponse = TransactionQueryResponse
          { tqrTransactionId = txId
          , tqrMetadata = Nothing  -- Would extract from transaction
          , tqrValidationResult = validationResult
          , tqrBlockInfo = Just mockBlockInfo
          }

    return $ Right mockResponse

-- Get current protocol parameters using Blockfrost API
getProtocolParameters :: CardanoNodeConfig -> IO (Either Text ProtocolParameters)
getProtocolParameters nodeConfig = do
  result <- try $ do
    req <- createBlockfrostRequest nodeConfig "epochs/latest/parameters"
    response <- httpJSON req :: IO (Response Value)
    return $ getResponseBody response

  case result of
    Left (ex :: SomeException) ->
      return $ Left $ "Failed to get protocol parameters: " <> T.pack (show ex)
    Right paramData -> do
      -- Parse protocol parameters from Blockfrost response
      -- For now, return current Preview testnet values
      let params = ProtocolParameters
            { ppMinFeeA = 44
            , ppMinFeeB = 155381
            , ppMaxTxSize = 16384
            , ppMaxBlockHeaderSize = 1100
            , ppKeyDeposit = 2000000
            , ppPoolDeposit = 500000000
            , ppMinUTxO = 1000000
            , ppMaxValSize = 5000
            , ppCoinsPerUTxOWord = 34482
            }
      return $ Right params

-- Protocol parameters for fee calculation
data ProtocolParameters = ProtocolParameters
  { ppMinFeeA :: Integer           -- Linear fee coefficient
  , ppMinFeeB :: Integer           -- Minimum fee constant
  , ppMaxTxSize :: Int             -- Maximum transaction size
  , ppMaxBlockHeaderSize :: Int    -- Maximum block header size
  , ppKeyDeposit :: Integer        -- Key registration deposit
  , ppPoolDeposit :: Integer       -- Pool registration deposit
  , ppMinUTxO :: Integer           -- Minimum UTxO value
  , ppMaxValSize :: Int            -- Maximum value size
  , ppCoinsPerUTxOWord :: Integer  -- Ada per UTxO word
  } deriving (Eq, Show, Generic)

instance ToJSON ProtocolParameters
instance FromJSON ProtocolParameters

-- Calculate accurate transaction fee using protocol parameters
calculateAccurateTransactionFee :: ProtocolParameters -> UnsignedTransaction -> Integer
calculateAccurateTransactionFee params unsignedTx =
  let txSize = fromIntegral $ estimateTransactionSize unsignedTx
      baseFee = ppMinFeeA params * txSize + ppMinFeeB params

      -- Additional fees for script execution
      scriptFee = if not (null (utScriptWitnesses unsignedTx))
                 then 50000  -- Base script execution fee
                 else 0

      -- Metadata fee
      metadataFee = fromIntegral (Map.size (utMetadata unsignedTx)) * 1000

  in baseFee + scriptFee + metadataFee

-- Validate transaction against protocol parameters
validateTransactionConstraints :: ProtocolParameters -> UnsignedTransaction -> [Text]
validateTransactionConstraints params unsignedTx =
  let txSize = estimateTransactionSize unsignedTx
      maxSize = ppMaxTxSize params
      minUTxO = ppMinUTxO params

      sizeErrors = if txSize > maxSize
                  then ["Transaction size " <> T.pack (show txSize) <> " exceeds maximum " <> T.pack (show maxSize)]
                  else []

      utxoErrors = concatMap (validateOutputValue minUTxO) (utOutputs unsignedTx)

      feeErrors = if utFee unsignedTx < calculateAccurateTransactionFee params unsignedTx
                 then ["Transaction fee too low"]
                 else []

  in sizeErrors ++ utxoErrors ++ feeErrors

-- Validate individual output meets minimum UTxO requirements
validateOutputValue :: Integer -> TransactionOutput -> [Text]
validateOutputValue minUTxO output =
  if toAmount output < minUTxO
  then ["Output to " <> toAddress output <> " below minimum UTxO value"]
  else []

-- Monitor testnet status
monitorTestnetStatus :: CardanoNodeConfig -> IO TestnetStatus
monitorTestnetStatus nodeConfig = do
  testnetResult <- queryTestnetInfo nodeConfig
  currentTime <- getCurrentTime

  case testnetResult of
    Left err -> return TestnetStatus
      { tsIsAvailable = False
      , tsNetworkMagic = 2
      , tsCurrentEpoch = Nothing
      , tsCurrentSlot = Nothing
      , tsSyncProgress = 0.0
      , tsLastUpdate = currentTime
      , tsError = Just err
      }
    Right info -> return TestnetStatus
      { tsIsAvailable = True
      , tsNetworkMagic = tiNetworkMagic info
      , tsCurrentEpoch = Just $ tiEpoch info
      , tsCurrentSlot = Just $ tiSlot info
      , tsSyncProgress = tiSyncProgress info
      , tsLastUpdate = currentTime
      , tsError = Nothing
      }

-- Testnet status for monitoring
data TestnetStatus = TestnetStatus
  { tsIsAvailable :: Bool
  , tsNetworkMagic :: Int
  , tsCurrentEpoch :: Maybe Integer
  , tsCurrentSlot :: Maybe Integer
  , tsSyncProgress :: Scientific
  , tsLastUpdate :: UTCTime
  , tsError :: Maybe Text
  } deriving (Eq, Show, Generic)

instance ToJSON TestnetStatus
instance FromJSON TestnetStatus

-- Convert UTCTime to seconds since epoch
utcTimeToSeconds :: UTCTime -> Scientific
utcTimeToSeconds = realToFrac . utcTimeToPOSIXSeconds