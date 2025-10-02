{-# LANGUAGE OverloadedStrings #-}

module MolADT.Cache where

import Data.Text (Text)
import Control.Concurrent.STM (TVar, newTVarIO, readTVar, writeTVar, atomically)
import Data.Map.Strict (Map)
import qualified Data.Map.Strict as Map

-- Simple in-memory cache for molecular validation results
type CacheKey = Text
type CacheValue = Text  -- Simplified - would store actual results

data Cache = Cache
  { cacheMap :: TVar (Map CacheKey CacheValue)
  }

-- Initialize empty cache
newCache :: IO Cache
newCache = do
  cacheMapVar <- newTVarIO Map.empty
  return Cache { cacheMap = cacheMapVar }

-- Get value from cache
getCached :: Cache -> CacheKey -> IO (Maybe CacheValue)
getCached cache key = do
  cacheData <- atomically $ readTVar (cacheMap cache)
  return $ Map.lookup key cacheData

-- Store value in cache
putCache :: Cache -> CacheKey -> CacheValue -> IO ()
putCache cache key value = do
  atomically $ do
    cacheData <- readTVar (cacheMap cache)
    writeTVar (cacheMap cache) (Map.insert key value cacheData)