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
import PlutusValidator.Config (Config, loadEnvConfig, validateConfig, configPort, configHost, configMolAdtUrl, configLogLevel, configTestnetMagic, configBlockfrostBaseUrl, configBlockfrostApiKey)
import PlutusValidator.Client (checkMolAdtHealthSimple)
import PlutusValidator.Types (csStatus)

main :: IO ()
main = do
  -- Load configuration from environment variables
  config <- loadEnvConfig

  -- Validate configuration and exit if errors
  let configErrors = validateConfig config
  if not (null configErrors) then do
    putStrLn "❌ Configuration validation failed:"
    mapM_ (\err -> putStrLn $ "  • " ++ show err) configErrors
    putStrLn "\nPlease check your environment variables and try again."
    return ()
  else do
    putStrLn "╔══════════════════════════════════════════════════════════╗"
    putStrLn "║            Plutus Validator Service v0.1.0               ║"
    putStrLn "║                 ChimiaDAO Project                        ║"
    putStrLn "╚══════════════════════════════════════════════════════════╝"
    putStrLn ""

    -- Log loaded configuration
    putStrLn "⚙️  Configuration loaded:"
    putStrLn $ "  Port: " ++ show (configPort config)
    putStrLn $ "  Host: " ++ show (configHost config)
    putStrLn $ "  Log Level: " ++ show (configLogLevel config)
    putStrLn $ "  Testnet Magic: " ++ show (configTestnetMagic config)
    putStrLn $ "  Blockfrost URL: " ++ show (configBlockfrostBaseUrl config)
    putStrLn $ "  API Key: " ++ if configBlockfrostApiKey config == Nothing then "❌ Missing" else "✅ Configured"
    putStrLn ""

    putStrLn $ "🚀 Service starting on http://" ++ show (configHost config) ++ ":" ++ show (configPort config)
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
    let networkName = if configTestnetMagic config == 1 then "Preprod" else "Preview"
    putStrLn $ "  Cardano " ++ networkName ++ " testnet"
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