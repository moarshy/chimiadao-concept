{-# LANGUAGE OverloadedStrings #-}

module Main where

import Test.Tasty
import Test.Tasty.HUnit
import Test.Tasty.QuickCheck

import qualified Test.MolADT.Types
import qualified Test.MolADT.Parser
import qualified Test.MolADT.Validation
import qualified Test.MolADT.Properties
import qualified Test.MolADT.API
import qualified Test.Integration

main :: IO ()
main = defaultMain tests

tests :: TestTree
tests = testGroup "Molecular ADT Service Tests"
  [ Test.MolADT.Types.tests
  , Test.MolADT.Parser.tests
  , Test.MolADT.Validation.tests
  , Test.MolADT.Properties.tests
  , Test.MolADT.API.tests
  , Test.Integration.tests
  ]