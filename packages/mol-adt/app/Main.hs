{-# LANGUAGE OverloadedStrings #-}

module Main where

import Network.Wai (Application)
import Network.Wai.Handler.Warp (run)
import Network.Wai.Middleware.Cors (cors, simpleCorsResourcePolicy, corsRequestHeaders, corsMethods)
import Network.HTTP.Types.Method (methodGet, methodPost, methodOptions)
import Control.Monad.IO.Class (liftIO)

-- Import our API
import MolADT.API (molADTApp)
import MolADT.Config (defaultConfig, configPort)

main :: IO ()
main = do
  putStrLn "Starting Molecular ADT Service..."
  putStrLn $ "Service will run on http://localhost:" ++ show (configPort defaultConfig)
  putStrLn "Available endpoints:"
  putStrLn "  GET  /health                     - Health check"
  putStrLn "  POST /validate                   - Validate molecular structure"
  putStrLn "  POST /properties                 - Calculate molecular properties"
  putStrLn "  POST /reaction/analyze           - Analyze chemical reactions"
  putStrLn "  GET  /samples                    - Get sample molecules"
  putStrLn "  GET  /samples/{moleculeName}     - Get specific sample molecule"
  putStrLn ""
  putStrLn "Using chemalgprog library for molecular representation and validation"
  putStrLn "Ready to accept requests..."

  run (configPort defaultConfig) corsApp
  where
    corsApp :: Application
    corsApp = cors (const $ Just corsPolicy) molADTApp

    corsPolicy = simpleCorsResourcePolicy
      { corsRequestHeaders = ["Content-Type"]
      , corsMethods = [methodGet, methodPost, methodOptions]
      }