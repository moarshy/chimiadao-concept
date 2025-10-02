{-# LANGUAGE OverloadedStrings #-}

module Test.MolADT.Types where

import Test.Tasty
import Test.Tasty.HUnit
import Data.Aeson (encode, decode)

import MolADT.Types
import SampleMolecules (water)

tests :: TestTree
tests = testGroup "Types Tests"
  [ testGroup "JSON Serialization"
    [ testCase "ValidationRequest JSON roundtrip" testValidationRequestJSON
    , testCase "ValidationResponse JSON roundtrip" testValidationResponseJSON
    , testCase "MolecularProperties JSON serialization" testMolecularPropertiesJSON
    ]
  , testGroup "Type Constructors"
    [ testCase "Default ValidationOptions" testDefaultValidationOptions
    , testCase "MoleculeInfo creation" testMoleculeInfoCreation
    ]
  ]

testValidationRequestJSON :: Assertion
testValidationRequestJSON = do
  let request = ValidationRequest
        { sdfContent = Just "sample sdf content"
        , smiles = Nothing
        , options = defaultValidationOptions
        }
  let encoded = encode request
  let decoded = decode encoded :: Maybe ValidationRequest
  decoded @?= Just request

testValidationResponseJSON :: Assertion
testValidationResponseJSON = do
  let response = ValidationResponse
        { isValid = True
        , molecule = Nothing
        , properties = Nothing
        , errors = []
        , warnings = []
        }
  let encoded = encode response
  let decoded = decode encoded :: Maybe ValidationResponse
  decoded @?= Just response

testMolecularPropertiesJSON :: Assertion
testMolecularPropertiesJSON = do
  let props = MolecularProperties
        { molecularWeight = Just 18.015
        , logP = Just (-0.74)
        , polarAtomCount = Just 1
        , surfaceArea = Just 28.0
        , bondOrderSum = Just 2.0
        , heavyAtomCount = Just 1
        , halogenCount = Just 0
        , aromaticRings = Nothing
        , rotableBonds = Just 0
        }
  let encoded = encode props
  let decoded = decode encoded :: Maybe MolecularProperties
  decoded @?= Just props

testDefaultValidationOptions :: Assertion
testDefaultValidationOptions = do
  let opts = defaultValidationOptions
  includeProperties opts @?= True
  validateStructure opts @?= True
  calculateDescriptors opts @?= True

testMoleculeInfoCreation :: Assertion
testMoleculeInfoCreation = do
  let molInfo = createMoleculeInfo water "test-water"
  moleculeId molInfo @?= "test-water"
  atomCount molInfo @?= 3  -- H-O-H
  bondCount molInfo @?= 2  -- Two O-H bonds