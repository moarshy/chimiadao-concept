{-# LANGUAGE OverloadedStrings #-}

module PlutusValidator.Storage where

import Data.Text (Text)
import qualified Data.Text as T
import qualified Data.Text.Encoding as T
import Data.ByteString (ByteString)
import qualified Data.ByteString as BS
import Data.Aeson (encode, ToJSON)
import Data.ByteString.Lazy (toStrict)
import Text.Regex.Posix ((=~))
import Crypto.Hash (hash, SHA256(..), Digest)

import PlutusValidator.Types

-- IPFS Integration for Chemical Data Storage
-- Handles content addressing and hash validation for decentralized storage

-- IPFS hash patterns (CIDv0 and CIDv1)
ipfsHashRegexCIDv0 :: String
ipfsHashRegexCIDv0 = "^Qm[1-9A-HJ-NP-Za-km-z]{44}$"

ipfsHashRegexCIDv1 :: String
ipfsHashRegexCIDv1 = "^b[A-Za-z0-9]{58}$"

-- Validate IPFS hash format
validateIPFSHash :: Text -> Bool
validateIPFSHash hashText =
  let hashStr = T.unpack hashText
  in hashStr =~ ipfsHashRegexCIDv0 || hashStr =~ ipfsHashRegexCIDv1

-- IPFS hash validation result
data IPFSValidationResult = IPFSValidationResult
  { ivrIsValid :: Bool
  , ivrHashType :: Maybe Text  -- "CIDv0" or "CIDv1"
  , ivrError :: Maybe Text
  } deriving (Eq, Show)

-- Comprehensive IPFS hash validation
validateIPFSHashDetailed :: Text -> IPFSValidationResult
validateIPFSHashDetailed hashText
  | T.null hashText = IPFSValidationResult False Nothing (Just "Empty hash")
  | T.length hashText < 44 = IPFSValidationResult False Nothing (Just "Hash too short")
  | T.length hashText > 64 = IPFSValidationResult False Nothing (Just "Hash too long")
  | isCIDv0 = IPFSValidationResult True (Just "CIDv0") Nothing
  | isCIDv1 = IPFSValidationResult True (Just "CIDv1") Nothing
  | otherwise = IPFSValidationResult False Nothing (Just "Invalid hash format")
  where
    hashStr = T.unpack hashText
    isCIDv0 = hashStr =~ ipfsHashRegexCIDv0
    isCIDv1 = hashStr =~ ipfsHashRegexCIDv1

-- Generate content hash for chemical data (for future IPFS pinning)
generateContentHash :: ToJSON a => a -> Text
generateContentHash content =
  let contentBytes = toStrict $ encode content
      hashBytes = hash contentBytes :: Digest SHA256
  in T.pack $ show hashBytes

-- Create IPFS reference for metadata
generateIPFSReference :: ReactionData -> IO (Maybe Text)
generateIPFSReference reactionData = do
  -- For now, generate a deterministic hash based on reaction content
  -- In a real implementation, this would upload to IPFS and return the actual hash
  let contentHash = generateContentHash reactionData
      -- Simulate IPFS CIDv0 format (starts with Qm, total length 46)
      -- Pad or truncate to get exactly 44 characters after "Qm"
      paddedHash = T.take 44 (contentHash <> T.replicate 44 "0")
      simulatedIPFSHash = "Qm" <> paddedHash

  return $ Just simulatedIPFSHash

-- IPFS storage metadata
data IPFSStorageMetadata = IPFSStorageMetadata
  { ismHash :: Text
  , ismSize :: Maybe Integer  -- Size in bytes
  , ismContentType :: Text
  , ismDescription :: Text
  } deriving (Eq, Show)

-- Create storage metadata for chemical data
createStorageMetadata :: Text -> ReactionData -> IPFSStorageMetadata
createStorageMetadata ipfsHash reactionData = IPFSStorageMetadata
  { ismHash = ipfsHash
  , ismSize = Nothing  -- Would be populated by actual IPFS client
  , ismContentType = "application/json"
  , ismDescription = "ChimiaDAO chemical reaction data: " <> rdReactionId reactionData
  }

-- Validate IPFS reference in CIP-68 metadata
validateMetadataIPFSReference :: CIP68Metadata -> [Text]
validateMetadataIPFSReference metadata =
  case cip68IpfsHash metadata of
    Nothing -> []  -- IPFS hash is optional
    Just ipfsHash ->
      let validation = validateIPFSHashDetailed ipfsHash
      in if ivrIsValid validation
         then []
         else maybe ["Unknown IPFS validation error"] pure (ivrError validation)

-- Extract IPFS references from transaction metadata
extractIPFSReferences :: CIP68Metadata -> [Text]
extractIPFSReferences metadata =
  case cip68IpfsHash metadata of
    Nothing -> []
    Just hash -> [hash]

-- IPFS content verification (placeholder for future implementation)
data ContentVerification = ContentVerification
  { cvHashMatches :: Bool
  , cvContentAvailable :: Bool
  , cvSizeMatches :: Maybe Bool
  } deriving (Eq, Show)

-- Verify IPFS content (future implementation)
verifyIPFSContent :: Text -> ReactionData -> IO ContentVerification
verifyIPFSContent _ipfsHash _expectedData = do
  -- Placeholder implementation
  -- In reality, would fetch from IPFS and compare content
  return ContentVerification
    { cvHashMatches = True  -- Assume valid for placeholder
    , cvContentAvailable = True
    , cvSizeMatches = Nothing
    }

-- IPFS URL generation for different gateways
generateIPFSUrls :: Text -> [Text]
generateIPFSUrls ipfsHash =
  [ "https://ipfs.io/ipfs/" <> ipfsHash
  , "https://gateway.pinata.cloud/ipfs/" <> ipfsHash
  , "https://cloudflare-ipfs.com/ipfs/" <> ipfsHash
  , "https://dweb.link/ipfs/" <> ipfsHash
  ]

-- Check if IPFS hash is in metadata
hasIPFSReference :: CIP68Metadata -> Bool
hasIPFSReference metadata = case cip68IpfsHash metadata of
  Nothing -> False
  Just _ -> True