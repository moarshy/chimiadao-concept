{-# LANGUAGE OverloadedStrings #-}

module Test.PlutusValidator.Validator (validatorTests) where

import Test.Tasty
import Test.Tasty.HUnit
import qualified Data.Text as T

import PlutusValidator.Validator
import PlutusValidator.Types

-- Chemical validator tests
validatorTests :: TestTree
validatorTests = testGroup "Validator Tests"
  [ testCase "Validate balanced chemical reaction" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-balanced"
            , rdReactants = [ChemicalCompound "H2O" "H2O" Nothing 2.0]
            , rdProducts = [ChemicalCompound "H2" "H2" Nothing 2.0, ChemicalCompound "O2" "O2" Nothing 1.0]
            , rdConditions = [ReactionCondition "temperature" "298K" (Just "K")]
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction defaultValidatorConfig reactionData

      cvrIsValid result @?= True
      cvrErrors result @?= []

  , testCase "Reject unbalanced required reaction" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-unbalanced"
            , rdReactants = [ChemicalCompound "H2O" "H2O" Nothing 1.0]
            , rdProducts = [ChemicalCompound "H2" "H2" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = False
            }

      let result = validateChemicalReaction defaultValidatorConfig reactionData

      cvrIsValid result @?= False
      assertBool "Should have balance error" (any (T.isInfixOf "not balanced") (cvrErrors result))

  , testCase "Reject insufficient reactants" $ do
      let config = defaultValidatorConfig { vcMinReactants = 2 }
          reactionData = ReactionData
            { rdReactionId = "test-insufficient"
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1.0]
            , rdProducts = [ChemicalCompound "B" "B" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction config reactionData

      cvrIsValid result @?= False
      assertBool "Should have reactant count error" (any (T.isInfixOf "Insufficient reactants") (cvrErrors result))

  , testCase "Reject too many reactants" $ do
      let config = defaultValidatorConfig { vcMaxReactants = 2 }
          reactionData = ReactionData
            { rdReactionId = "test-too-many"
            , rdReactants = [ ChemicalCompound "A" "A" Nothing 1.0
                            , ChemicalCompound "B" "B" Nothing 1.0
                            , ChemicalCompound "C" "C" Nothing 1.0
                            ]
            , rdProducts = [ChemicalCompound "D" "D" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction config reactionData

      cvrIsValid result @?= False
      assertBool "Should have too many reactants error" (any (T.isInfixOf "Too many reactants") (cvrErrors result))

  , testCase "Reject empty reaction ID" $ do
      let reactionData = ReactionData
            { rdReactionId = ""
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1.0]
            , rdProducts = [ChemicalCompound "B" "B" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction defaultValidatorConfig reactionData

      cvrIsValid result @?= False
      assertBool "Should have empty ID error" (any (T.isInfixOf "cannot be empty") (cvrErrors result))

  , testCase "Reject invalid condition types" $ do
      let config = defaultValidatorConfig { vcAllowedConditions = ["temperature", "pressure"] }
          reactionData = ReactionData
            { rdReactionId = "test-invalid-conditions"
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1.0]
            , rdProducts = [ChemicalCompound "B" "B" Nothing 1.0]
            , rdConditions = [ReactionCondition "invalid_type" "100" Nothing]
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction config reactionData

      cvrIsValid result @?= False
      assertBool "Should have invalid condition error" (any (T.isInfixOf "Invalid condition type") (cvrErrors result))

  , testCase "Generate deterministic validation hash" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-hash"
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1.0]
            , rdProducts = [ChemicalCompound "B" "B" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      let hash1 = generateValidationHash reactionData
          hash2 = generateValidationHash reactionData

      hash1 @?= hash2
      assertBool "Hash should not be empty" (not $ T.null hash1)

  , testCase "Different reactions have different hashes" $ do
      let reactionData1 = ReactionData "test1" [ChemicalCompound "A" "A" Nothing 1.0] [] [] True
          reactionData2 = ReactionData "test2" [ChemicalCompound "B" "B" Nothing 1.0] [] [] True

      let hash1 = generateValidationHash reactionData1
          hash2 = generateValidationHash reactionData2

      assertBool "Different reactions should have different hashes" (hash1 /= hash2)

  , testCase "Generate warnings for complex reactions" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-complex"
            , rdReactants = [ ChemicalCompound "A" "A" Nothing 1.0
                            , ChemicalCompound "B" "B" Nothing 1.0
                            , ChemicalCompound "C" "C" Nothing 1.0
                            , ChemicalCompound "D" "D" Nothing 1.0
                            , ChemicalCompound "E" "E" Nothing 1.0
                            , ChemicalCompound "F" "F" Nothing 1.0  -- 6 reactants
                            ]
            , rdProducts = [ChemicalCompound "Product" "P" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction defaultValidatorConfig reactionData

      cvrIsValid result @?= True  -- Should be valid but have warnings
      assertBool "Should have complexity warning" (any (T.isInfixOf "High reactant complexity") (cvrWarnings result))

  , testCase "Generate warnings for no conditions" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-no-conditions"
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1.0]
            , rdProducts = [ChemicalCompound "B" "B" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction defaultValidatorConfig reactionData

      assertBool "Should have condition warning" (any (T.isInfixOf "No reaction conditions") (cvrWarnings result))

  , testCase "Detect duplicate compounds" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-duplicates"
            , rdReactants = [ChemicalCompound "Water1" "H2O" Nothing 1.0, ChemicalCompound "Water2" "H2O" Nothing 1.0]
            , rdProducts = [ChemicalCompound "Hydrogen" "H2" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      let result = validateChemicalReaction defaultValidatorConfig reactionData

      assertBool "Should warn about duplicate compounds" (any (T.isInfixOf "Duplicate compound") (cvrWarnings result))

  , testCase "Estimate validation cost" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-cost"
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1.0, ChemicalCompound "B" "B" Nothing 1.0]
            , rdProducts = [ChemicalCompound "C" "C" Nothing 1.0]
            , rdConditions = [ReactionCondition "temp" "300K" Nothing]
            , rdIsBalanced = False  -- Unbalanced costs more
            }

      let cost = estimateValidationCost reactionData

      assertBool "Cost should be positive" (cost > 0)
      assertBool "Cost should be reasonable" (cost < 1000000)  -- Less than 1 ADA

  , testCase "Generate script address" $ do
      let config = defaultValidatorConfig
      let address = generateScriptAddress config

      assertBool "Address should start with addr_test1" (T.isPrefixOf "addr_test1" address)
      assertBool "Address should be reasonable length" (T.length address > 50)

  , testCase "Simulate on-chain validation" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-onchain"
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1.0]
            , rdProducts = [ChemicalCompound "B" "B" Nothing 1.0]
            , rdConditions = []
            , rdIsBalanced = True
            }

      result <- simulateOnChainValidation reactionData

      cvrIsValid result @?= True
      assertBool "Should have validation hash" (not $ T.null $ cvrValidationHash result)
  ]