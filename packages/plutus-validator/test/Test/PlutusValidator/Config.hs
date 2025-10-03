{-# LANGUAGE OverloadedStrings #-}

module Test.PlutusValidator.Config (configTests) where

import Test.Tasty
import Test.Tasty.HUnit

import PlutusValidator.Config

configTests :: TestTree
configTests = testGroup "Config Tests"
  [ testCase "Default config has correct port" $
      configPort defaultConfig @?= 3001

  , testCase "Preview testnet magic number" $
      configTestnetMagic previewTestnetConfig @?= 2

  , testCase "Preprod testnet magic number" $
      configTestnetMagic preprodTestnetConfig @?= 1

  , testCase "Default mol-adt URL" $
      configMolAdtUrl defaultConfig @?= "http://localhost:3002"
  ]