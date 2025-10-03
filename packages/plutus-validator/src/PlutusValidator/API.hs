{-# LANGUAGE DataKinds #-}
{-# LANGUAGE TypeOperators #-}
{-# LANGUAGE OverloadedStrings #-}

module PlutusValidator.API where

import Data.Text (Text)
import qualified Data.Text as T
import qualified Data.Text.Encoding as T
import qualified Data.Map.Strict as Map
import Data.Time (getCurrentTime, formatTime, defaultTimeLocale)
import Data.ByteString.Lazy (toStrict)
import Servant
import Control.Monad.IO.Class (liftIO)

-- Import our types and modules
import PlutusValidator.Types
import PlutusValidator.Config
import PlutusValidator.Client
import PlutusValidator.CIP68
import PlutusValidator.Storage
import PlutusValidator.Transaction
import PlutusValidator.Validator
import PlutusValidator.Cardano

-- Define the API using Servant's type-level DSL
type PlutusValidatorAPI =
       -- Health check endpoint
       "health" :> Get '[JSON] HealthStatus

       -- Transaction building endpoint
  :<|> "transaction" :> "build" :> ReqBody '[JSON] TransactionRequest :> Post '[JSON] TransactionResponse

       -- Transaction query endpoint
  :<|> "transaction" :> "query" :> ReqBody '[JSON] TransactionQueryRequest :> Post '[JSON] TransactionQueryResponse

       -- Metadata validation endpoint
  :<|> "metadata" :> "validate" :> ReqBody '[JSON] MetadataValidationRequest :> Post '[JSON] MetadataValidationResponse

       -- Get transaction by ID
  :<|> "transaction" :> Capture "transactionId" Text :> Get '[JSON] TransactionQueryResponse

-- Server implementation
plutusValidatorServer :: Config -> Server PlutusValidatorAPI
plutusValidatorServer config =
       healthHandler config
  :<|> transactionBuildHandler config
  :<|> transactionQueryHandler
  :<|> metadataValidationHandler
  :<|> transactionGetHandler

-- Health check handler
healthHandler :: Config -> Handler HealthStatus
healthHandler config = do
  currentTime <- liftIO getCurrentTime
  let timestamp = T.pack $ formatTime defaultTimeLocale "%Y-%m-%dT%H:%M:%S%z" currentTime

  -- Check mol-adt connection
  molAdtStatus <- liftIO $ checkMolAdtHealthSimple config

  -- Check Cardano connection
  cardanoStatus <- liftIO $ checkCardanoConnection config

  let overallStatus = case csStatus molAdtStatus of
        "connected" -> "healthy"
        "error" -> "degraded"
        _ -> "unknown"

  return HealthStatus
    { status = overallStatus
    , timestamp = timestamp
    , version = "0.1.0"
    , dependencies = Map.fromList
        [ ("plutus-core", "placeholder-1.0.0")
        , ("cardano-api", "placeholder-8.0.0")
        , ("servant", "0.19")
        , ("aeson", "2.0")
        , ("mol-adt-service", T.pack $ show (configMolAdtUrl config))
        ]
    , molAdtConnection = molAdtStatus
    , cardanoConnection = cardanoStatus
    }

-- Transaction building handler with full transaction building
transactionBuildHandler :: Config -> TransactionRequest -> Handler TransactionResponse
transactionBuildHandler config request = do
  -- Use the real transaction building functionality
  result <- liftIO $ buildTransaction request

  case result of
    Left errors -> do
      -- Convert PlutusValidatorError list to old API response format
      let primaryError = if null errors
                        then PlutusValidatorError "UNKNOWN_ERROR" "Unknown transaction building error" Nothing Nothing
                        else head errors

      currentTime <- liftIO getCurrentTime
      return TransactionResponse
        { tsTransactionCbor = ""
        , tsMetadata = createPlaceholderMetadata currentTime (pveMessage primaryError)
        , tsEstimatedFee = 0
        , tsTransactionId = Nothing
        , tsErrors = errors
        }

    Right response -> do
      -- The response from buildTransaction is already a TransactionResponse
      return response

  where
    createPlaceholderMetadata time errorMsg = CIP68Metadata
      { cip68Version = "1.0"
      , cip68ChemicalData = ChemicalMetadata
          { cmReactionId = rdReactionId (trReactionData request)
          , cmReactionHash = "error-placeholder"
          , cmSummary = "Error: " <> errorMsg
          , cmProperties = Map.empty
          }
      , cip68IpfsHash = trIpfsHash request
      , cip68Timestamp = time
      }

-- Transaction query handler using real Cardano integration
transactionQueryHandler :: TransactionQueryRequest -> Handler TransactionQueryResponse
transactionQueryHandler request = do
  result <- liftIO $ queryTransaction (tqTransactionId request)

  case result of
    Left err -> do
      currentTime <- liftIO getCurrentTime
      let validationResult = ValidationResult
            { vrIsValid = False
            , vrValidationDate = currentTime
            , vrValidatorVersion = "0.1.0"
            , vrErrors = [PlutusValidatorError "CARDANO_QUERY_ERROR" err Nothing Nothing]
            }

      return TransactionQueryResponse
        { tqrTransactionId = tqTransactionId request
        , tqrMetadata = Nothing
        , tqrValidationResult = validationResult
        , tqrBlockInfo = Nothing
        }

    Right queryResponse -> do
      -- The queryResponse is already a TransactionQueryResponse
      return queryResponse

-- Metadata validation handler with full CIP-68 compliance checking
metadataValidationHandler :: MetadataValidationRequest -> Handler MetadataValidationResponse
metadataValidationHandler request = do
  let metadata = mvrMetadata request
      checkCIP68 = mvrCheckCIP68Compliance request

  -- Perform comprehensive validation
  let compliance = validateCIP68Compliance metadata
      metadataSize = toInteger $ calculateMetadataSize metadata
      ipfsErrors = validateMetadataIPFSReference metadata
      cardanoErrors = validateCardanoConstraints metadata

  -- Check if validation should include CIP-68 compliance
  let allErrors = if checkCIP68
                  then ipfsErrors ++ cardanoErrors ++
                       (if not (c68FormatCompliant compliance)
                        then ["CIP-68 format compliance failed"]
                        else []) ++
                       (if not (c68SizeCompliant compliance)
                        then ["CIP-68 size compliance failed"]
                        else [])
                  else ipfsErrors ++ cardanoErrors

  let isValid = null allErrors && (not checkCIP68 || (c68FormatCompliant compliance && c68SizeCompliant compliance))

  let validationErrors = map (\errText -> PlutusValidatorError "VALIDATION_ERROR" errText Nothing Nothing) allErrors

  return MetadataValidationResponse
    { mvrIsValid = isValid
    , mvrCompliance = compliance
    , mvrEstimatedSize = metadataSize
    , mvrErrors = validationErrors
    }

-- Get transaction by ID handler using real Cardano integration
transactionGetHandler :: Text -> Handler TransactionQueryResponse
transactionGetHandler transactionId = do
  result <- liftIO $ queryTransaction transactionId

  case result of
    Left err -> do
      currentTime <- liftIO getCurrentTime
      let validationResult = ValidationResult
            { vrIsValid = False
            , vrValidationDate = currentTime
            , vrValidatorVersion = "0.1.0"
            , vrErrors = [PlutusValidatorError "CARDANO_QUERY_ERROR" err Nothing Nothing]
            }

      return TransactionQueryResponse
        { tqrTransactionId = transactionId
        , tqrMetadata = Nothing
        , tqrValidationResult = validationResult
        , tqrBlockInfo = Nothing
        }

    Right queryResponse -> do
      -- The queryResponse is already a TransactionQueryResponse
      return queryResponse

-- Proxy for the API (needed by Servant)
plutusValidatorAPI :: Proxy PlutusValidatorAPI
plutusValidatorAPI = Proxy

-- Application combining all endpoints
plutusValidatorApp :: Config -> Application
plutusValidatorApp config = serve plutusValidatorAPI (plutusValidatorServer config)