{-# LANGUAGE OverloadedStrings #-}

module Main where

import Network.Wai (Application)
import Network.Wai.Handler.Warp (run, defaultSettings, setPort, setHost)
import Network.Wai.Middleware.Cors (cors, simpleCorsResourcePolicy, corsRequestHeaders, corsMethods)
import Network.Wai.Middleware.RequestLogger (logStdout)
import Network.HTTP.Types.Method (methodGet, methodPost, methodOptions, methodPut, methodDelete)
import Control.Exception (catch, SomeException)
import System.IO (hPutStrLn, stderr)

-- Import our API and config
import PlutusValidator.API (plutusValidatorApp)
import PlutusValidator.Config (Config, defaultConfig, configPort, configHost, configMolAdtUrl)
import PlutusValidator.Client (checkMolAdtHealthSimple)
import PlutusValidator.Types (csStatus)

main :: IO ()
main = do
  let config = defaultConfig

  putStrLn "╔══════════════════════════════════════════════════════════╗"
  putStrLn "║            Plutus Validator Service v0.1.0               ║"
  putStrLn "║                 ChimiaDAO Project                        ║"
  putStrLn "╚══════════════════════════════════════════════════════════╝"
  putStrLn ""
  putStrLn $ "🚀 Service starting on http://localhost:" ++ show (configPort config)
  putStrLn ""
  putStrLn "📡 Available API endpoints:"
  putStrLn "  GET  /health                          - Service health and status"
  putStrLn "  POST /transaction/build               - Build unsigned Cardano transaction"
  putStrLn "  POST /transaction/query               - Query transaction validation status"
  putStrLn "  POST /metadata/validate               - Validate CIP-68 metadata compliance"
  putStrLn "  GET  /transaction/{id}                - Get transaction details by ID"
  putStrLn ""
  putStrLn "🔗 Integration services:"
  putStrLn $ "  mol-adt service: " ++ show (configMolAdtUrl config)
  putStrLn "  Cardano Preview testnet (placeholder)"
  putStrLn ""

  -- Check mol-adt service connectivity
  putStrLn "🔍 Checking service dependencies..."
  molAdtStatus <- checkMolAdtHealthSimple config
  case csStatus molAdtStatus of
    "connected" -> putStrLn "✅ mol-adt service: Connected"
    "error" -> putStrLn "❌ mol-adt service: Connection failed"
    _ -> putStrLn "⚠️  mol-adt service: Unknown status"

  putStrLn ""
  putStrLn "🌐 Starting HTTP server with enhanced CORS and logging..."

  let app = logStdout $ corsApp config
  let settings = setHost "*4" $ setPort (configPort config) defaultSettings

  putStrLn "✅ Ready to accept requests!"
  putStrLn ""

  run (configPort config) app `catch` handleException

  where
    corsApp :: Config -> Application
    corsApp config = cors (const $ Just corsPolicy) (plutusValidatorApp config)

    corsPolicy = simpleCorsResourcePolicy
      { corsRequestHeaders = ["Content-Type", "Authorization", "X-Requested-With"]
      , corsMethods = [methodGet, methodPost, methodOptions, methodPut, methodDelete]
      }

    handleException :: SomeException -> IO ()
    handleException e = do
      hPutStrLn stderr $ "💥 Server error: " ++ show e
      putStrLn "Server shutting down due to error."