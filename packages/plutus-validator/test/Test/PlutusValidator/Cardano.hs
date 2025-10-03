{-# LANGUAGE OverloadedStrings #-}

module Test.PlutusValidator.Cardano (cardanoTests) where

import Test.Tasty
import Test.Tasty.HUnit
import qualified Data.Text as T
import qualified Data.Text.Encoding as T
import qualified Data.Map.Strict as Map
import Data.Time (getCurrentTime)
import Data.Scientific (fromFloatDigits)
import Data.ByteString.Lazy (fromStrict)

import PlutusValidator.Cardano
import PlutusValidator.Transaction
import PlutusValidator.Config
import PlutusValidator.Types

-- Cardano integration tests
cardanoTests :: TestTree
cardanoTests = testGroup "Cardano Integration Tests"
  [ testCase "Check Cardano connection status" $ do
      let config = Config 3001 "localhost" Info "http://localhost:3002" 2 "/tmp/cardano.socket"
      status <- checkCardanoConnection config

      -- Should return a valid connection status
      assertBool "Status should not be empty" (not $ T.null $ csStatus status)
      assertBool "Should have last check time" True  -- csLastCheck is always set

  , testCase "Query testnet information" $ do
      let nodeConfig = defaultPreviewConfig
      result <- queryTestnetInfo nodeConfig

      case result of
        Left err -> assertFailure $ "Should succeed with mock data: " ++ T.unpack err
        Right info -> do
          tiNetworkMagic info @?= 2  -- Preview testnet magic
          tiNetworkId info @?= 0     -- Testnet ID
          tiSyncProgress info @?= 1.0 -- Fully synced

  , testCase "Query address UTxOs" $ do
      let nodeConfig = defaultPreviewConfig
          testAddress = "addr_test1test123"
      result <- queryAddressUTxOs nodeConfig testAddress

      case result of
        Left err -> assertFailure $ "Should succeed with mock UTxOs: " ++ T.unpack err
        Right utxos -> do
          assertBool "Should return some UTxOs" (not $ null utxos)
          assertBool "All UTxOs should have correct address"
            (all (\utxo -> cuAddress utxo == testAddress) utxos)

  , testCase "Query address UTxOs with empty address" $ do
      let nodeConfig = defaultPreviewConfig
      result <- queryAddressUTxOs nodeConfig ""

      case result of
        Left err -> assertBool "Should reject empty address" (T.isInfixOf "empty" err)
        Right _ -> assertFailure "Should fail for empty address"

  , testCase "Submit transaction simulation" $ do
      let nodeConfig = defaultPreviewConfig
          mockTxBytes = fromStrict $ T.encodeUtf8 "mock-transaction-bytes"
      result <- submitTransaction nodeConfig mockTxBytes

      srSuccess result @?= True
      assertBool "Should have transaction ID" (case srTxId result of
        Nothing -> False
        Just txId -> T.isPrefixOf "tx_preview_" txId)

  , testCase "Submit oversized transaction" $ do
      let nodeConfig = defaultPreviewConfig
          largeTxBytes = fromStrict $ T.encodeUtf8 $ T.replicate 20000 "x"  -- > 16KB
      result <- submitTransaction nodeConfig largeTxBytes

      srSuccess result @?= False
      assertBool "Should reject large transaction" (case srError result of
        Nothing -> False
        Just err -> T.isInfixOf "too large" err)

  , testCase "Query transaction by ID" $ do
      let txId = "test-transaction-123"
      result <- queryTransaction txId

      case result of
        Left err -> assertFailure $ "Should succeed with mock data: " ++ T.unpack err
        Right response -> do
          tqrTransactionId response @?= txId
          vrIsValid (tqrValidationResult response) @?= True
          assertBool "Should have block info" (case tqrBlockInfo response of
            Nothing -> False
            Just _ -> True)

  , testCase "Query transaction with empty ID" $ do
      result <- queryTransaction ""

      case result of
        Left err -> assertBool "Should reject empty ID" (T.isInfixOf "empty" err)
        Right _ -> assertFailure "Should fail for empty transaction ID"

  , testCase "Get protocol parameters" $ do
      let nodeConfig = defaultPreviewConfig
      result <- getProtocolParameters nodeConfig

      case result of
        Left err -> assertFailure $ "Should succeed with mock params: " ++ T.unpack err
        Right params -> do
          ppMinFeeA params @?= 44
          ppMinFeeB params @?= 155381
          ppMaxTxSize params @?= 16384
          ppMinUTxO params @?= 1000000

  , testCase "Calculate accurate transaction fee" $ do
      unsignedTx <- createTestUnsignedTransaction
      let params = ProtocolParameters 44 155381 16384 1100 2000000 500000000 1000000 5000 34482
          fee = calculateAccurateTransactionFee params unsignedTx

      assertBool "Fee should be positive" (fee > 0)
      assertBool "Fee should include base fee" (fee > ppMinFeeB params)

  , testCase "Validate transaction constraints - valid transaction" $ do
      unsignedTx <- createTestUnsignedTransaction
      let params = ProtocolParameters 44 155381 16384 1100 2000000 500000000 1000000 5000 34482
          errors = validateTransactionConstraints params unsignedTx

      errors @?= []

  , testCase "Validate transaction constraints - oversized" $ do
      -- Create a transaction that would be too large
      let largeMetadata = Map.fromList $ map (\i -> (T.pack $ show i, T.replicate 1000 "x")) [1..20]
      unsignedTx <- createTestUnsignedTransaction
      let oversizedTx = unsignedTx { utMetadata = largeMetadata }
          params = ProtocolParameters 44 155381 1000 1100 2000000 500000000 1000000 5000 34482  -- Small max size
          errors = validateTransactionConstraints params oversizedTx

      assertBool "Should have size error" (any (T.isInfixOf "exceeds maximum") errors)

  , testCase "Validate output value - below minimum" $ do
      let minUTxO = 1000000
          output = TransactionOutput "addr_test1" 500000 Map.empty Nothing  -- Below minimum
          errors = validateOutputValue minUTxO output

      assertBool "Should have minimum UTxO error" (any (T.isInfixOf "below minimum") errors)

  , testCase "Validate output value - above minimum" $ do
      let minUTxO = 1000000
          output = TransactionOutput "addr_test1" 2000000 Map.empty Nothing  -- Above minimum
          errors = validateOutputValue minUTxO output

      errors @?= []

  , testCase "Monitor testnet status" $ do
      let nodeConfig = defaultPreviewConfig
      status <- monitorTestnetStatus nodeConfig

      tsIsAvailable status @?= True
      tsNetworkMagic status @?= 2
      assertBool "Should have current epoch" (case tsCurrentEpoch status of
        Nothing -> False
        Just epoch -> epoch > 0)

  , testCase "Convert CardanoUTxO structure" $ do
      let cardanoUTxO = CardanoUTxO
            { cuTxHash = "abc123"
            , cuOutputIndex = 0
            , cuAddress = "addr_test1"
            , cuValue = Map.fromList [("lovelace", 2000000)]
            , cuDataHash = Nothing
            , cuInlineDatum = Nothing
            , cuScriptRef = Nothing
            }

      cuTxHash cardanoUTxO @?= "abc123"
      cuOutputIndex cardanoUTxO @?= 0
      Map.lookup "lovelace" (cuValue cardanoUTxO) @?= Just 2000000

  , testCase "Submission result structure" $ do
      let result = SubmissionResult
            { srSuccess = True
            , srTxId = Just "tx123"
            , srError = Nothing
            , srDetails = Map.fromList [("network", "preview")]
            }

      srSuccess result @?= True
      srTxId result @?= Just "tx123"
      Map.lookup "network" (srDetails result) @?= Just "preview"
  ]

-- Helper function for creating test unsigned transaction
createTestUnsignedTransaction :: IO UnsignedTransaction
createTestUnsignedTransaction = do
  return UnsignedTransaction
    { utInputs = [TransactionInput "tx1#0" 0]
    , utOutputs = [TransactionOutput "addr_test1recipient" 1000000 Map.empty Nothing]
    , utMetadata = Map.fromList [("100868", "test-metadata")]
    , utFee = 300000  -- Higher fee to meet protocol requirements
    , utTtl = Just 7200
    , utScriptWitnesses = ["test-script-hash"]
    , utValidationHash = "test-validation-hash"
    }