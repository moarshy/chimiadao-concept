{-# LANGUAGE OverloadedStrings #-}

module Test.MolADT.Properties where

import Test.Tasty
import Test.Tasty.HUnit

import MolADT.Properties
import SampleMolecules (water, methane)

tests :: TestTree
tests = testGroup "Properties Tests"
  [ testGroup "Molecular Property Calculation"
    [ testCase "Water properties calculation" testWaterProperties
    , testCase "Methane properties calculation" testMethaneProperties
    ]
  ]

testWaterProperties :: Assertion
testWaterProperties = do
  props <- calculateProperties water
  -- Check that some properties are calculated
  case molecularWeight props of
    Just mw -> mw > 0 @? "Molecular weight should be positive"
    Nothing -> assertFailure "Molecular weight should be calculated"

testMethaneProperties :: Assertion
testMethaneProperties = do
  props <- calculateProperties methane
  -- Check that heavy atom count makes sense for methane (should have 1 carbon)
  case heavyAtomCount props of
    Just count -> count >= 1 @? "Methane should have at least 1 heavy atom (carbon)"
    Nothing -> assertFailure "Heavy atom count should be calculated"