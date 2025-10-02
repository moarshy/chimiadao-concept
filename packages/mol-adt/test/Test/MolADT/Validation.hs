{-# LANGUAGE OverloadedStrings #-}

module Test.MolADT.Validation where

import Test.Tasty
import Test.Tasty.HUnit

import MolADT.Types
import MolADT.Validation
import SampleMolecules (water, methane)

tests :: TestTree
tests = testGroup "Validation Tests"
  [ testGroup "Molecular Structure Validation"
    [ testCase "Water molecule validation" testWaterValidation
    , testCase "Methane molecule validation" testMethaneValidation
    , testCase "Validation with options disabled" testValidationDisabled
    ]
  ]

testWaterValidation :: Assertion
testWaterValidation = do
  let options = defaultValidationOptions { validateStructure = True }
  let (errors, warnings) = validateMolecularStructure water options
  length errors @?= 0  -- Water should be valid

testMethaneValidation :: Assertion
testMethaneValidation = do
  let options = defaultValidationOptions { validateStructure = True }
  let (errors, warnings) = validateMolecularStructure methane options
  length errors @?= 0  -- Methane should be valid

testValidationDisabled :: Assertion
testValidationDisabled = do
  let options = defaultValidationOptions { validateStructure = False }
  let (errors, warnings) = validateMolecularStructure water options
  length errors @?= 0  -- No validation performed
  length warnings @?= 0