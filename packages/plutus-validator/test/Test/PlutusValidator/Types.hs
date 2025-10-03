{-# LANGUAGE OverloadedStrings #-}

module Test.PlutusValidator.Types (typesTests) where

import Test.Tasty
import Test.Tasty.HUnit
import Data.Aeson (encode, decode)

import PlutusValidator.Types

typesTests :: TestTree
typesTests = testGroup "Types Tests"
  [ testCase "TransactionRequest JSON serialization" $
      let request = TransactionRequest
            { trMolAdtValidationId = "test-id"
            , trReactionData = ReactionData
                { rdReactionId = "reaction-1"
                , rdReactants = []
                , rdProducts = []
                , rdConditions = []
                , rdIsBalanced = False
                }
            , trIpfsHash = Nothing
            , trWalletAddress = "addr_test123"
            }
          encoded = encode request
          decoded = decode encoded
      in decoded @?= Just request

  , testCase "PlutusValidatorError creation" $
      let error = PlutusValidatorError "TEST_ERROR" "Test message" Nothing Nothing
      in pveErrorCode error @?= "TEST_ERROR"

  , testCase "HealthStatus default structure" $
      let health = HealthStatus "healthy" "2024-01-01" "0.1.0" mempty
            (ConnectionStatus "connected" (error "time") Nothing Nothing)
            (ConnectionStatus "connected" (error "time") Nothing Nothing)
      in status health @?= "healthy"
  ]