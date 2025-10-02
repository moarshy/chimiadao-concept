{-# LANGUAGE OverloadedStrings #-}

module MolADT.Config where

import Data.Text (Text)

-- Service configuration
data Config = Config
  { configPort :: Int
  , configHost :: Text
  , configLogLevel :: LogLevel
  , configCacheSize :: Int
  } deriving (Eq, Show)

data LogLevel = Debug | Info | Warning | Error
  deriving (Eq, Show, Ord)

-- Default configuration
defaultConfig :: Config
defaultConfig = Config
  { configPort = 3002
  , configHost = "localhost"
  , configLogLevel = Info
  , configCacheSize = 1000
  }