{-# LANGUAGE OverloadedStrings #-}
{-# LANGUAGE DeriveGeneric #-}

module PlutusValidator.Config where

import Data.Text (Text)
import qualified Data.Text as T
import Data.Aeson (ToJSON, FromJSON, (.:), (.=), withObject, object)
import GHC.Generics (Generic)
import Control.Exception (try, SomeException)
import System.Environment (lookupEnv)

-- Service configuration
data Config = Config
  { configPort :: Int
  , configHost :: Text
  , configLogLevel :: LogLevel
  , configMolAdtUrl :: Text
  , configTestnetMagic :: Int
  , configNodeSocketPath :: FilePath
  , configBlockfrostApiKey :: Maybe Text
  , configBlockfrostBaseUrl :: Text
  } deriving (Eq, Show, Generic)

data LogLevel = Debug | Info | Warning | Error
  deriving (Eq, Show, Ord)

-- Default configuration
defaultConfig :: Config
defaultConfig = Config
  { configPort = 3001
  , configHost = "localhost"
  , configLogLevel = Info
  , configMolAdtUrl = "http://localhost:3002"
  , configTestnetMagic = 2  -- Preview testnet
  , configNodeSocketPath = "/tmp/node.socket"
  , configBlockfrostApiKey = Nothing
  , configBlockfrostBaseUrl = "https://cardano-preview.blockfrost.io/api/v0"
  }

-- Preview testnet configuration
previewTestnetConfig :: Config
previewTestnetConfig = defaultConfig
  { configTestnetMagic = 2
  , configBlockfrostBaseUrl = "https://cardano-preview.blockfrost.io/api/v0"
  }

-- Preprod testnet configuration
preprodTestnetConfig :: Config
preprodTestnetConfig = defaultConfig
  { configTestnetMagic = 1
  , configBlockfrostBaseUrl = "https://cardano-preprod.blockfrost.io/api/v0"
  }

-- Load Blockfrost API key from environment
loadBlockfrostApiKey :: IO (Maybe Text)
loadBlockfrostApiKey = do
  envKey <- lookupEnv "BLOCKFROST_API_KEY"
  return $ fmap T.pack envKey

-- Create config with environment variables
configWithEnv :: IO Config
configWithEnv = do
  apiKey <- loadBlockfrostApiKey
  return defaultConfig { configBlockfrostApiKey = apiKey }