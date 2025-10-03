{-# LANGUAGE OverloadedStrings #-}

module Test.PlutusValidator.Transaction (transactionTests) where

import Test.Tasty
import Test.Tasty.HUnit
import qualified Data.Text as T
import qualified Data.Map.Strict as Map
import Data.Time (getCurrentTime)
import Data.Aeson (encode, decode)

import PlutusValidator.Transaction
import PlutusValidator.Validator
import PlutusValidator.Types
import PlutusValidator.CIP68

-- Transaction building and validation tests
transactionTests :: TestTree
transactionTests = testGroup "Transaction Tests"
  [ testCase "Build transaction with valid request" $ do
      request <- createTestTransactionRequest
      result <- buildTransaction request

      case result of
        Left errors -> assertFailure $ "Expected success, got errors: " ++ show errors
        Right response -> do
          -- Verify transaction response structure
          assertBool "Transaction ID should not be empty" (case tsTransactionId response of
            Nothing -> False
            Just txId -> not $ T.null txId)
          assertBool "Fee should be positive" (tsEstimatedFee response > 0)
          assertBool "CBOR should not be empty" (not $ T.null $ tsTransactionCbor response)
          assertBool "Should have no validation errors" (null $ tsErrors response)

  , testCase "Build transaction with invalid reaction ID" $ do
      baseRequest <- createTestTransactionRequest
      let invalidReactionData = (trReactionData baseRequest) { rdReactionId = "" }
          request = baseRequest { trReactionData = invalidReactionData }
      result <- buildTransaction request

      case result of
        Left errors -> do
          assertBool "Should have at least one error" (not $ null errors)
        Right _ -> assertFailure "Expected failure for empty reaction ID"

  , testCase "UTxO selection with sufficient funds" $ do
      let requiredAmount = 1500000  -- 1.5 ADA
      result <- selectUTxOs "addr_test123" requiredAmount

      case result of
        Left err -> assertFailure $ "UTxO selection failed: " ++ show err
        Right selection -> do
          assertBool "Should select at least one UTxO" (not $ null $ usSelectedInputs selection)
          assertBool "Total selected should be >= required" (usTotalSelected selection >= requiredAmount)

  , testCase "UTxO selection with large amount" $ do
      let requiredAmount = 20000000  -- 20 ADA (more than available)
      result <- selectUTxOs "addr_test123" requiredAmount

      case result of
        Left err -> assertFailure $ "UTxO selection failed: " ++ show err
        Right selection -> do
          -- Should still work by selecting all available UTxOs
          assertBool "Should select all available UTxOs" (not $ null $ usSelectedInputs selection)

  , testCase "Estimate transaction fee" $ do
      request <- createTestTransactionRequest
      fee <- estimateTransactionFee request

      assertBool "Fee should be positive" (fee > 0)
      assertBool "Fee should be reasonable (< 1 ADA)" (fee < 1000000)

  , testCase "Generate transaction ID deterministically" $ do
      unsignedTx1 <- createTestUnsignedTransaction
      unsignedTx2 <- createTestUnsignedTransaction

      let txId1 = generateTransactionId unsignedTx1
          txId2 = generateTransactionId unsignedTx2

      txId1 @?= txId2  -- Same transaction should have same ID

  , testCase "UTxO sorting by amount" $ do
      let utxos = [ createTestUTxO "tx1" 1000000
                  , createTestUTxO "tx2" 3000000
                  , createTestUTxO "tx3" 2000000
                  ]
          sorted = sortUTxOsByAmount utxos
          amounts = map utxoAmount sorted

      amounts @?= [1000000, 2000000, 3000000]

  , testCase "UTxO to input conversion" $ do
      let utxo = createTestUTxO "tx123#1" 5000000
          input = utxoToInput utxo

      tiUtxoId input @?= "tx123#1"
      tiWitnessIndex input @?= 0

  , testCase "Transaction fee calculation" $ do
      let inputs = [TransactionInput "tx1#0" 0, TransactionInput "tx2#1" 0]
          outputs = [TransactionOutput "addr1" 1000000 Map.empty Nothing]
          metadata = Map.fromList [("100868", "test-metadata")]

      let fee = calculateTransactionFee inputs outputs metadata

      assertBool "Fee should include base fee" (fee > 155381)
      assertBool "Fee should account for inputs/outputs" (fee > 200000)

  , testCase "Transaction size estimation" $ do
      unsignedTx <- createTestUnsignedTransaction

      let size = estimateTransactionSize unsignedTx

      assertBool "Size should be positive" (size > 0)
      assertBool "Size should be reasonable" (size < 16384)  -- Less than max tx size

  , testCase "Transaction hash generation" $ do
      let inputs = [TransactionInput "tx1#0" 0]
          outputs = [TransactionOutput "addr1" 1000000 Map.empty Nothing]
          metadata = Map.fromList [("test", "metadata")]
          fee = 200000

      let hash1 = generateTransactionHash inputs outputs metadata fee
          hash2 = generateTransactionHash inputs outputs metadata fee

      hash1 @?= hash2  -- Same inputs should produce same hash
      assertBool "Hash should not be empty" (not $ T.null hash1)

  , testCase "Transaction construction with change output" $ do
      request <- createTestTransactionRequest
      let reactionData = trReactionData request
      metadata <- generateCIP68Metadata reactionData Nothing
      validationResult <- simulateOnChainValidation reactionData

      let selection = UTxOSelection
            { usSelectedInputs = [createTestUTxO "tx1#0" 5000000]
            , usChangeOutput = Just $ TransactionOutput "change_addr" 3500000 Map.empty Nothing
            , usTotalSelected = 5000000
            , usExcess = 3500000
            }

      unsignedTx <- constructUnsignedTransaction request metadata selection validationResult

      length (utOutputs unsignedTx) @?= 2  -- Primary + change output
      assertBool "Should have transaction metadata" (not $ Map.null $ utMetadata unsignedTx)
      assertBool "Should reference validator script" (not $ null $ utScriptWitnesses unsignedTx)
  ]

-- Helper functions for creating test data

createTestTransactionRequest :: IO TransactionRequest
createTestTransactionRequest = do
  reactionData <- createTestReactionData
  return $ TransactionRequest
    { trMolAdtValidationId = "test-reaction-1"
    , trReactionData = reactionData
    , trIpfsHash = Just "QmTestHash123456789012345678901234567890123456"
    , trWalletAddress = "addr_test1sender123"
    }

createTestReactionData :: IO ReactionData
createTestReactionData = return $ ReactionData
  { rdReactionId = "test-reaction-1"
  , rdReactants = [ChemicalCompound "Water" "H2O" Nothing 2.0]
  , rdProducts = [ChemicalCompound "Hydrogen" "H2" Nothing 2.0, ChemicalCompound "Oxygen" "O2" Nothing 1.0]
  , rdConditions = [ReactionCondition "temperature" "298K" (Just "K")]
  , rdIsBalanced = True
  }

createTestUTxO :: T.Text -> Integer -> UTxO
createTestUTxO txId amount = UTxO
  { utxoId = txId
  , utxoAddress = "addr_test1test123"
  , utxoAmount = amount
  , utxoAssets = Map.empty
  , utxoScriptRef = Nothing
  }

createTestUnsignedTransaction :: IO UnsignedTransaction
createTestUnsignedTransaction = do
  return UnsignedTransaction
    { utInputs = [TransactionInput "tx1#0" 0]
    , utOutputs = [TransactionOutput "addr_test1recipient" 1000000 Map.empty Nothing]
    , utMetadata = Map.fromList [("100868", "test-cip68-metadata")]
    , utFee = 200000
    , utTtl = Just 7200
    , utScriptWitnesses = [validatorScriptHash]
    , utValidationHash = "test-validation-hash"
    }