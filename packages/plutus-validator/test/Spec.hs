{-# LANGUAGE OverloadedStrings #-}

module Main (main) where

import Test.Tasty
import Test.Tasty.HUnit

-- Import our test modules
import Test.PlutusValidator.Types
import Test.PlutusValidator.Config
import Test.PlutusValidator.API
import Test.PlutusValidator.CIP68
import Test.PlutusValidator.Storage
import Test.PlutusValidator.Transaction
import Test.PlutusValidator.Validator
import Test.PlutusValidator.Cardano
import Test.Integration

main :: IO ()
main = defaultMain tests

tests :: TestTree
tests = testGroup "Plutus Validator Tests"
  [ testGroup "Unit Tests"
      [ typesTests
      , configTests
      , apiTests
      , cip68Tests
      , storageTests
      , transactionTests
      , validatorTests
      , cardanoTests
      ]
  , testGroup "Integration Tests"
      [ integrationTests
      ]
  ]