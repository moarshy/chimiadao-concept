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

-- Load configuration from environment variables with fallback to defaults
-- Supported environment variables:
-- - PORT: Service port (default: 3001)
-- - HOST: Service host (default: "localhost")
-- - LOG_LEVEL: Logging level - DEBUG, INFO, WARNING, ERROR (default: INFO)
-- - MOL_ADT_URL: Molecular ADT service URL (default: "http://localhost:3002")
-- - CARDANO_NETWORK: Network selection - preview, preprod (default: preview)
-- - NODE_SOCKET_PATH: Cardano node socket path (default: "/tmp/node.socket")
-- - BLOCKFROST_API_KEY: Blockfrost API key (required for blockchain operations)

loadEnvConfig :: IO Config
loadEnvConfig = do
  port <- readEnvWithDefault "PORT" (configPort defaultConfig) readInt
  host <- readEnvWithDefault "HOST" (configHost defaultConfig) T.pack
  logLevel <- readEnvWithDefault "LOG_LEVEL" (configLogLevel defaultConfig) parseLogLevel
  molAdtUrl <- readEnvWithDefault "MOL_ADT_URL" (configMolAdtUrl defaultConfig) T.pack
  network <- readEnvWithDefault "CARDANO_NETWORK" "preview" id
  socketPath <- readEnvWithDefault "NODE_SOCKET_PATH" (configNodeSocketPath defaultConfig) id
  apiKey <- loadBlockfrostApiKey

  let (testnetMagic, blockfrostUrl) = getNetworkConfig network

  return Config
    { configPort = port
    , configHost = host
    , configLogLevel = logLevel
    , configMolAdtUrl = molAdtUrl
    , configTestnetMagic = testnetMagic
    , configNodeSocketPath = socketPath
    , configBlockfrostApiKey = apiKey
    , configBlockfrostBaseUrl = blockfrostUrl
    }

-- Load Blockfrost API key from environment
loadBlockfrostApiKey :: IO (Maybe Text)
loadBlockfrostApiKey = do
  envKey <- lookupEnv "BLOCKFROST_API_KEY"
  return $ fmap T.pack envKey

-- Parse network configuration
getNetworkConfig :: String -> (Int, Text)
getNetworkConfig network = case network of
  "preprod" -> (1, "https://cardano-preprod.blockfrost.io/api/v0")
  "preview" -> (2, "https://cardano-preview.blockfrost.io/api/v0")
  _ -> (2, "https://cardano-preview.blockfrost.io/api/v0")  -- Default to preview

-- Helper function to read environment variable with default and parsing
readEnvWithDefault :: String -> a -> (String -> a) -> IO a
readEnvWithDefault envVar defaultValue parser = do
  envValue <- lookupEnv envVar
  case envValue of
    Nothing -> return defaultValue
    Just value -> return $ parser value

-- Parse integer from string
readInt :: String -> Int
readInt str = case reads str of
  [(x, "")] -> x
  _ -> error $ "Invalid integer value: " ++ str

-- Parse log level from string
parseLogLevel :: String -> LogLevel
parseLogLevel str = case map toLower str of
  "debug" -> Debug
  "info" -> Info
  "warning" -> Warning
  "error" -> Error
  _ -> Info  -- Default to Info for unknown values
  where
    toLower c
      | c >= 'A' && c <= 'Z' = toEnum (fromEnum c + 32)
      | otherwise = c

-- Create config with environment variables (backward compatibility)
configWithEnv :: IO Config
configWithEnv = loadEnvConfig

-- Validate configuration and return errors if any
validateConfig :: Config -> [Text]
validateConfig config =
  let portErrors = if configPort config < 1 || configPort config > 65535
                   then ["Port must be between 1 and 65535"]
                   else []

      apiKeyErrors = if configBlockfrostApiKey config == Nothing
                     then ["BLOCKFROST_API_KEY environment variable is required"]
                     else []

      urlErrors = if T.null (configMolAdtUrl config)
                  then ["MOL_ADT_URL cannot be empty"]
                  else []

  in portErrors ++ apiKeyErrors ++ urlErrors