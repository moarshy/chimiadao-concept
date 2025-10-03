{-# LANGUAGE OverloadedStrings #-}

module Test.PlutusValidator.CIP68 (cip68Tests) where

import Test.Tasty
import Test.Tasty.HUnit
import qualified Data.Map.Strict as Map
import qualified Data.Text as T
import Data.Time (getCurrentTime)

import PlutusValidator.CIP68
import PlutusValidator.Types
import PlutusValidator.Storage

-- CIP-68 implementation tests
cip68Tests :: TestTree
cip68Tests = testGroup "CIP-68 Tests"
  [ testCase "Generate CIP-68 metadata from reaction data" $ do
      let reactionData = ReactionData
            { rdReactionId = "test-reaction-1"
            , rdReactants = [ChemicalCompound "Water" "H2O" Nothing 1.0]
            , rdProducts = [ChemicalCompound "Hydrogen" "H2" Nothing 1.0, ChemicalCompound "Oxygen" "O2" Nothing 0.5]
            , rdConditions = [ReactionCondition "temperature" "298K" (Just "K")]
            , rdIsBalanced = True
            }

      metadata <- generateCIP68Metadata reactionData (Just "QmTestHash123456789012345678901234567890123456")

      -- Test metadata structure
      cip68Version metadata @?= "1.0"
      cmReactionId (cip68ChemicalData metadata) @?= "test-reaction-1"
      cip68IpfsHash metadata @?= Just "QmTestHash123456789012345678901234567890123456"

  , testCase "Validate CIP-68 compliance for valid metadata" $ do
      let reactionData = ReactionData "test" [] [] [] True
      metadata <- generateCIP68Metadata reactionData Nothing

      let compliance = validateCIP68Compliance metadata

      c68FormatCompliant compliance @?= True
      c68SizeCompliant compliance @?= True
      length (c68MissingFields compliance) @?= 0

  , testCase "Calculate metadata size within limits" $ do
      let reactionData = ReactionData "test" [] [] [] True
      metadata <- generateCIP68Metadata reactionData Nothing

      let size = calculateMetadataSize metadata

      -- Should be well within 16KB limit for simple reaction
      assertBool "Metadata size should be reasonable" (size < 1000)
      assertBool "Metadata size should be positive" (size > 0)

  , testCase "Generate reaction hash deterministically" $ do
      let reactionData1 = ReactionData "test" [ChemicalCompound "A" "A" Nothing 1] [] [] True
          reactionData2 = ReactionData "test" [ChemicalCompound "A" "A" Nothing 1] [] [] True
          reactionData3 = ReactionData "test" [ChemicalCompound "B" "B" Nothing 1] [] [] True

      let hash1 = generateReactionHash reactionData1
          hash2 = generateReactionHash reactionData2
          hash3 = generateReactionHash reactionData3

      -- Same reaction data should produce same hash
      hash1 @?= hash2

      -- Different reaction data should produce different hash
      assertBool "Different reactions should have different hashes" (hash1 /= hash3)

  , testCase "Extract chemical properties correctly" $ do
      let reactionData = ReactionData
            { rdReactionId = "prop-test"
            , rdReactants = [ChemicalCompound "A" "A" Nothing 1, ChemicalCompound "B" "B" Nothing 1]
            , rdProducts = [ChemicalCompound "C" "C" Nothing 1]
            , rdConditions = [ReactionCondition "temp" "300K" Nothing]
            , rdIsBalanced = False
            }

      let properties = extractChemicalProperties reactionData

      Map.lookup "balanced" properties @?= Just "false"
      Map.lookup "reactant_count" properties @?= Just "2"
      Map.lookup "product_count" properties @?= Just "1"
      Map.lookup "condition_count" properties @?= Just "1"

  , testCase "Optimize metadata for size constraints" $ do
      -- Create metadata with large summary that needs optimization
      let reactionData = ReactionData "test" [] [] [] True
      baseMetadata <- generateCIP68Metadata reactionData Nothing

      let largeProperties = Map.fromList $ map (\i -> ("prop" <> T.pack (show i), "value" <> T.pack (show i))) [1..100]
          chemData = cip68ChemicalData baseMetadata
          largeChemData = chemData { cmProperties = largeProperties }
          largeMetadata = baseMetadata { cip68ChemicalData = largeChemData }

      let optimized = optimizeMetadata largeMetadata
          optimizedSize = calculateMetadataSize optimized
          originalSize = calculateMetadataSize largeMetadata

      -- Optimized should be smaller or same size
      assertBool "Optimized metadata should not be larger" (optimizedSize <= originalSize)

  , testCase "Validate Cardano constraints" $ do
      let reactionData = ReactionData "cardano-test" [] [] [] True
      metadata <- generateCIP68Metadata reactionData Nothing

      let errors = validateCardanoConstraints metadata

      -- Should have no errors for simple metadata
      errors @?= []
  ]