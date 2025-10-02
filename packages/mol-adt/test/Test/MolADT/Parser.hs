{-# LANGUAGE OverloadedStrings #-}

module Test.MolADT.Parser where

import Test.Tasty
import Test.Tasty.HUnit

import MolADT.Types
import MolADT.Parser

tests :: TestTree
tests = testGroup "Parser Tests"
  [ testGroup "Known Molecule Parsing"
    [ testCase "Parse water by name" testParseWaterByName
    , testCase "Parse methane by formula" testParseMethodaneByFormula
    , testCase "Parse hydrogen by formula" testParseHydrogenByFormula
    , testCase "Unknown molecule returns Nothing" testUnknownMolecule
    ]
  , testGroup "Input Processing"
    [ testCase "Empty request returns error" testEmptyRequest
    , testCase "SMILES not implemented message" testSmilesNotImplemented
    ]
  ]

testParseWaterByName :: Assertion
testParseWaterByName = do
  let result = parseKnownMolecule "water" defaultValidationOptions
  case result of
    Just response -> do
      isValid response @?= True
      case molecule response of
        Just molInfo -> moleculeId molInfo @?= "water"
        Nothing -> assertFailure "Expected molecule info"
    Nothing -> assertFailure "Expected successful parse"

testParseMethodaneByFormula :: Assertion
testParseMethodaneByFormula = do
  let result = parseKnownMolecule "CH4" defaultValidationOptions
  case result of
    Just response -> do
      isValid response @?= True
      case molecule response of
        Just molInfo -> moleculeId molInfo @?= "methane"
        Nothing -> assertFailure "Expected molecule info"
    Nothing -> assertFailure "Expected successful parse"

testParseHydrogenByFormula :: Assertion
testParseHydrogenByFormula = do
  let result = parseKnownMolecule "H2" defaultValidationOptions
  case result of
    Just response -> isValid response @?= True
    Nothing -> assertFailure "Expected successful parse"

testUnknownMolecule :: Assertion
testUnknownMolecule = do
  let result = parseKnownMolecule "unknownmolecule" defaultValidationOptions
  result @?= Nothing

testEmptyRequest :: Assertion
testEmptyRequest = do
  let request = ValidationRequest Nothing Nothing defaultValidationOptions
  response <- parseInput request
  isValid response @?= False
  length (errors response) @?= 1

testSmilesNotImplemented :: Assertion
testSmilesNotImplemented = do
  let request = ValidationRequest Nothing (Just "CCO") defaultValidationOptions
  response <- parseInput request
  isValid response @?= False
  case errors response of
    [err] -> errorCode err @?= "UNSUPPORTED_FORMAT"
    _ -> assertFailure "Expected single unsupported format error"