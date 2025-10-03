{-# LANGUAGE OverloadedStrings #-}

module PlutusValidator.CIP68 where

import Data.Text (Text)
import qualified Data.Text as T
import qualified Data.Text.Encoding as T
import Data.Time (getCurrentTime, formatTime, defaultTimeLocale)
import Data.Aeson (encode, Value(..), object, (.=))
import qualified Data.Map.Strict as Map
import Data.ByteString.Lazy (toStrict)
import qualified Data.ByteString as BS
import Crypto.Hash (hash, SHA256(..), Digest)
import qualified Data.ByteString.Char8 as C8

import PlutusValidator.Types

-- CIP-68 Metadata Implementation
-- Based on CIP-68: Datum Metadata Standard
-- https://github.com/cardano-foundation/CIPs/tree/master/CIP-0068

-- CIP-68 metadata label for chemical data (custom application)
cip68ChemicalDataLabel :: Integer
cip68ChemicalDataLabel = 100868  -- Custom label for chemical data

-- Maximum metadata size for Cardano transactions (16KB)
maxMetadataSize :: Int
maxMetadataSize = 16384

-- Generate CIP-68 compliant metadata from chemical data
generateCIP68Metadata :: ReactionData -> Maybe Text -> IO CIP68Metadata
generateCIP68Metadata reactionData ipfsHash = do
  currentTime <- getCurrentTime
  let reactionHash = generateReactionHash reactionData
      summary = generateReactionSummary reactionData
      properties = extractChemicalProperties reactionData

  return CIP68Metadata
    { cip68Version = "1.0"
    , cip68ChemicalData = ChemicalMetadata
        { cmReactionId = rdReactionId reactionData
        , cmReactionHash = reactionHash
        , cmSummary = summary
        , cmProperties = properties
        }
    , cip68IpfsHash = ipfsHash
    , cip68Timestamp = currentTime
    }

-- Generate hash for reaction data
generateReactionHash :: ReactionData -> Text
generateReactionHash reactionData =
  let reactionString = T.concat
        [ rdReactionId reactionData
        , T.intercalate "," (map ccFormula (rdReactants reactionData))
        , " -> "
        , T.intercalate "," (map ccFormula (rdProducts reactionData))
        ]
      hashBytes = hash (T.encodeUtf8 reactionString) :: Digest SHA256
  in T.pack $ show hashBytes

-- Generate human-readable reaction summary
generateReactionSummary :: ReactionData -> Text
generateReactionSummary reactionData =
  let reactantFormulas = map ccFormula (rdReactants reactionData)
      productFormulas = map ccFormula (rdProducts reactionData)
      balanceStatus = if rdIsBalanced reactionData then "balanced" else "unbalanced"
  in T.concat
     [ T.intercalate " + " reactantFormulas
     , " → "
     , T.intercalate " + " productFormulas
     , " (" <> balanceStatus <> ")"
     ]

-- Extract chemical properties for metadata
extractChemicalProperties :: ReactionData -> Map.Map Text Text
extractChemicalProperties reactionData = Map.fromList
  [ ("reaction_type", "synthesis") -- Default for now
  , ("balanced", if rdIsBalanced reactionData then "true" else "false")
  , ("reactant_count", T.pack $ show $ length (rdReactants reactionData))
  , ("product_count", T.pack $ show $ length (rdProducts reactionData))
  , ("condition_count", T.pack $ show $ length (rdConditions reactionData))
  , ("molecular_complexity", calculateMolecularComplexity reactionData)
  ]

-- Calculate molecular complexity score
calculateMolecularComplexity :: ReactionData -> Text
calculateMolecularComplexity reactionData =
  let totalMolecules = length (rdReactants reactionData) + length (rdProducts reactionData)
      totalConditions = length (rdConditions reactionData)
      complexityScore = totalMolecules + totalConditions
  in case complexityScore of
    n | n <= 2 -> "simple"
    n | n <= 5 -> "moderate"
    _ -> "complex"

-- Convert CIP68Metadata to Cardano metadata format
toCIP68MetadataMap :: CIP68Metadata -> Map.Map Integer Value
toCIP68MetadataMap metadata = Map.singleton cip68ChemicalDataLabel metadataValue
  where
    metadataValue = object
      [ "version" .= cip68Version metadata
      , "chemical_data" .= object
          [ "reaction_id" .= cmReactionId (cip68ChemicalData metadata)
          , "reaction_hash" .= cmReactionHash (cip68ChemicalData metadata)
          , "summary" .= cmSummary (cip68ChemicalData metadata)
          , "properties" .= cmProperties (cip68ChemicalData metadata)
          ]
      , "ipfs_hash" .= cip68IpfsHash metadata
      , "timestamp" .= formatTime defaultTimeLocale "%Y-%m-%dT%H:%M:%S%z" (cip68Timestamp metadata)
      ]

-- Calculate metadata size in bytes
calculateMetadataSize :: CIP68Metadata -> Int
calculateMetadataSize metadata =
  BS.length $ toStrict $ encode $ toCIP68MetadataMap metadata

-- Validate CIP-68 metadata compliance
validateCIP68Compliance :: CIP68Metadata -> CIP68Compliance
validateCIP68Compliance metadata =
  let metadataSize = calculateMetadataSize metadata
      requiredFields = ["version", "chemical_data", "timestamp"]
      presentFields = extractPresentFields metadata
      missingFields = filter (not . (`elem` presentFields)) requiredFields

      formatCompliant = null missingFields && isValidVersion (cip68Version metadata)
      sizeCompliant = metadataSize <= maxMetadataSize

  in CIP68Compliance
    { c68FormatCompliant = formatCompliant
    , c68SizeCompliant = sizeCompliant
    , c68FieldsPresent = presentFields
    , c68MissingFields = missingFields
    }

-- Extract present fields from metadata
extractPresentFields :: CIP68Metadata -> [Text]
extractPresentFields metadata =
  let baseFields = ["version", "chemical_data", "timestamp"]
      optionalFields = case cip68IpfsHash metadata of
        Just _ -> ["ipfs_hash"]
        Nothing -> []
  in baseFields ++ optionalFields

-- Validate version format
isValidVersion :: Text -> Bool
isValidVersion version = version == "1.0" -- Only support v1.0 for now

-- Optimize metadata for size constraints
optimizeMetadata :: CIP68Metadata -> CIP68Metadata
optimizeMetadata metadata =
  let currentSize = calculateMetadataSize metadata
  in if currentSize <= maxMetadataSize
     then metadata
     else optimizeForSize metadata

-- Optimize metadata by reducing content size
optimizeForSize :: CIP68Metadata -> CIP68Metadata
optimizeForSize metadata =
  let chemData = cip68ChemicalData metadata
      optimizedSummary = T.take 100 (cmSummary chemData) -- Truncate summary
      optimizedProperties = Map.take 5 (cmProperties chemData) -- Limit properties

      optimizedChemData = chemData
        { cmSummary = optimizedSummary
        , cmProperties = optimizedProperties
        }
  in metadata { cip68ChemicalData = optimizedChemData }

-- Validate metadata against Cardano constraints
validateCardanoConstraints :: CIP68Metadata -> [Text]
validateCardanoConstraints metadata =
  let size = calculateMetadataSize metadata
      errors = []

      sizeErrors = if size > maxMetadataSize
                   then ["Metadata size exceeds 16KB limit: " <> T.pack (show size) <> " bytes"]
                   else []

      versionErrors = if not (isValidVersion (cip68Version metadata))
                      then ["Invalid version format: " <> cip68Version metadata]
                      else []

  in errors ++ sizeErrors ++ versionErrors