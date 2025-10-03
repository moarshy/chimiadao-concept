{-# LANGUAGE OverloadedStrings #-}
{-# LANGUAGE DeriveGeneric #-}

module PlutusValidator.Validator where

import Data.Text (Text)
import qualified Data.Text as T
import Data.Aeson (ToJSON, FromJSON)
import GHC.Generics (Generic)
import Crypto.Hash (hash, SHA256(..), Digest)
import Data.ByteString (ByteString)
import qualified Data.ByteString.Char8 as BS8
import Data.Text.Encoding (encodeUtf8)

import PlutusValidator.Types

-- Chemical Data Validation Logic (Simplified without full Plutus)
-- This demonstrates the validation structure that would be implemented on-chain

-- Validator configuration for chemical data
data ValidatorConfig = ValidatorConfig
  { vcMinReactants :: Int
  , vcMaxReactants :: Int
  , vcRequireBalanced :: Bool
  , vcAllowedConditions :: [Text]
  } deriving (Eq, Show, Generic)

instance ToJSON ValidatorConfig
instance FromJSON ValidatorConfig

-- Default validation configuration
defaultValidatorConfig :: ValidatorConfig
defaultValidatorConfig = ValidatorConfig
  { vcMinReactants = 1
  , vcMaxReactants = 10
  , vcRequireBalanced = True
  , vcAllowedConditions = ["temperature", "pressure", "catalyst", "pH", "solvent"]
  }

-- Chemical validation result for validator logic
data ChemicalValidationResult = ChemicalValidationResult
  { cvrIsValid :: Bool
  , cvrErrors :: [Text]
  , cvrWarnings :: [Text]
  , cvrValidationHash :: Text
  } deriving (Eq, Show, Generic)

instance ToJSON ChemicalValidationResult
instance FromJSON ChemicalValidationResult

-- Core chemical reaction validator
validateChemicalReaction :: ValidatorConfig -> ReactionData -> ChemicalValidationResult
validateChemicalReaction config reactionData =
  let errors = validateReactionStructure config reactionData
      warnings = validateReactionOptimal reactionData
      isValid = null errors
      validationHash = generateValidationHash reactionData
  in ChemicalValidationResult
       { cvrIsValid = isValid
       , cvrErrors = errors
       , cvrWarnings = warnings
       , cvrValidationHash = validationHash
       }

-- Validate basic reaction structure
validateReactionStructure :: ValidatorConfig -> ReactionData -> [Text]
validateReactionStructure config reactionData =
  let reactantCount = length (rdReactants reactionData)
      productCount = length (rdProducts reactionData)
      conditions = rdConditions reactionData

      reactantErrors =
        if reactantCount < vcMinReactants config
        then ["Insufficient reactants: " <> T.pack (show reactantCount) <> " < " <> T.pack (show (vcMinReactants config))]
        else if reactantCount > vcMaxReactants config
        then ["Too many reactants: " <> T.pack (show reactantCount) <> " > " <> T.pack (show (vcMaxReactants config))]
        else []

      productErrors =
        if productCount == 0
        then ["No products specified"]
        else []

      balanceErrors =
        if vcRequireBalanced config && not (rdIsBalanced reactionData)
        then ["Reaction is not balanced"]
        else []

      conditionErrors = validateReactionConditions (vcAllowedConditions config) conditions

      emptyReactionError =
        if T.null (rdReactionId reactionData)
        then ["Reaction ID cannot be empty"]
        else []

  in reactantErrors ++ productErrors ++ balanceErrors ++ conditionErrors ++ emptyReactionError

-- Validate reaction conditions
validateReactionConditions :: [Text] -> [ReactionCondition] -> [Text]
validateReactionConditions allowedConditions conditions =
  let invalidConditions = filter (\condition ->
        rcType condition `notElem` allowedConditions) conditions
  in map (\condition -> "Invalid condition type: " <> rcType condition) invalidConditions

-- Generate optimal reaction warnings
validateReactionOptimal :: ReactionData -> [Text]
validateReactionOptimal reactionData =
  let reactantCount = length (rdReactants reactionData)
      conditionCount = length (rdConditions reactionData)

      complexityWarnings =
        if reactantCount > 5
        then ["High reactant complexity may affect validation performance"]
        else []

      conditionWarnings =
        if conditionCount == 0
        then ["No reaction conditions specified - consider adding temperature, pressure, etc."]
        else []

      duplicateWarnings = checkDuplicateCompounds (rdReactants reactionData ++ rdProducts reactionData)

  in complexityWarnings ++ conditionWarnings ++ duplicateWarnings

-- Check for duplicate chemical compounds
checkDuplicateCompounds :: [ChemicalCompound] -> [Text]
checkDuplicateCompounds compounds =
  let formulas = map ccFormula compounds
      duplicates = filter (\formula -> length (filter (== formula) formulas) > 1) formulas
      uniqueDuplicates = removeDuplicates duplicates
  in map (\formula -> "Duplicate compound detected: " <> formula) uniqueDuplicates
  where
    removeDuplicates [] = []
    removeDuplicates (x:xs) = x : removeDuplicates (filter (/= x) xs)

-- Generate deterministic validation hash
generateValidationHash :: ReactionData -> Text
generateValidationHash reactionData =
  let reactionStr = rdReactionId reactionData <>
                   T.intercalate "," (map ccFormula (rdReactants reactionData)) <>
                   T.intercalate "," (map ccFormula (rdProducts reactionData))
      hashBytes = hash (encodeUtf8 reactionStr) :: Digest SHA256
  in T.pack $ show hashBytes

-- Simulate on-chain validation (placeholder for actual Plutus implementation)
-- This would be replaced with actual Plutus validator scripts in production
simulateOnChainValidation :: ReactionData -> IO ChemicalValidationResult
simulateOnChainValidation reactionData = do
  -- In a real Plutus implementation, this would:
  -- 1. Compile to UPLC (Untyped Plutus Core)
  -- 2. Execute in the Plutus VM
  -- 3. Return validation result from on-chain execution

  let result = validateChemicalReaction defaultValidatorConfig reactionData

  -- Simulate some processing time
  return result

-- Validator script hash (simulated)
-- In real Plutus, this would be the actual script hash
validatorScriptHash :: Text
validatorScriptHash = "chimiadao_chemical_validator_v1_hash_placeholder"

-- Script address generation (simulated)
generateScriptAddress :: ValidatorConfig -> Text
generateScriptAddress config =
  let configStr = T.pack $ show config
      addressHash = hash (encodeUtf8 (validatorScriptHash <> configStr)) :: Digest SHA256
  in "addr_test1" <> T.take 54 (T.pack $ show addressHash)

-- Validation cost estimation (in Lovelace)
estimateValidationCost :: ReactionData -> Integer
estimateValidationCost reactionData =
  let baseExecution = 100000  -- Base execution cost
      reactantCost = fromIntegral (length (rdReactants reactionData)) * 10000
      productCost = fromIntegral (length (rdProducts reactionData)) * 10000
      conditionCost = fromIntegral (length (rdConditions reactionData)) * 5000
      complexityMultiplier = if rdIsBalanced reactionData then 1.0 else 1.2
  in round $ fromIntegral (baseExecution + reactantCost + productCost + conditionCost) * complexityMultiplier