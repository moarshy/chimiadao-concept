{-# LANGUAGE DataKinds #-}
{-# LANGUAGE TypeOperators #-}
{-# LANGUAGE OverloadedStrings #-}

module MolADT.API where

import Data.Text (Text)
import qualified Data.Text as T
import qualified Data.Map.Strict as Map
import Data.Time (getCurrentTime, formatTime, defaultTimeLocale, diffUTCTime)
import Data.String (fromString)
import Servant
import Control.Monad.IO.Class (liftIO)

-- Import chemalgprog modules
import Chem.Molecule (Molecule)
import SampleMolecules (water, methane, hydrogen)

-- Import our types and parser
import MolADT.Types
import MolADT.Parser (parseInput, calculateMolecularProperties)

-- Define the API using Servant's type-level DSL
type MolADTAPI =
       -- Health check endpoint
       "health" :> Get '[JSON] HealthStatus

       -- Molecule validation endpoint
  :<|> "validate" :> ReqBody '[JSON] ValidationRequest :> Post '[JSON] ValidationResponse

       -- Property calculation endpoint
  :<|> "properties" :> ReqBody '[JSON] PropertyRequest :> Post '[JSON] PropertyResponse

       -- Reaction analysis endpoint
  :<|> "reaction" :> "analyze" :> ReqBody '[JSON] ReactionAnalysisRequest :> Post '[JSON] ReactionAnalysisResponse

       -- Sample molecules endpoint
  :<|> "samples" :> Get '[JSON] [MoleculeInfo]

       -- Get specific sample molecule
  :<|> "samples" :> Capture "moleculeName" Text :> Get '[JSON] MoleculeInfo

-- Server implementation
molADTServer :: Server MolADTAPI
molADTServer =
       healthHandler
  :<|> validateHandler
  :<|> propertiesHandler
  :<|> reactionAnalysisHandler
  :<|> samplesHandler
  :<|> sampleMoleculeHandler

-- Health check handler
healthHandler :: Handler HealthStatus
healthHandler = do
  currentTime <- liftIO getCurrentTime
  let timestamp = T.pack $ formatTime defaultTimeLocale "%Y-%m-%dT%H:%M:%S%z" currentTime
  return HealthStatus
    { status = "healthy"
    , timestamp = timestamp
    , version = "0.1.0"
    , dependencies = Map.fromList
        [ ("chemalgprog", "git-latest")
        , ("servant", "0.19")
        , ("aeson", "2.0")
        ]
    }

-- Molecule validation handler
validateHandler :: ValidationRequest -> Handler ValidationResponse
validateHandler request = do
  liftIO $ parseInput request

-- Property calculation handler
propertiesHandler :: PropertyRequest -> Handler PropertyResponse
propertiesHandler request = do
  startTime <- liftIO getCurrentTime
  properties <- liftIO $ calculateMolecularProperties (targetMolecule request)
  endTime <- liftIO getCurrentTime

  let calculationTime = realToFrac (diffUTCTime endTime startTime)

  return PropertyResponse
    { responseMoleculeId = "calculated-properties"
    , calculatedProperties = properties
    , calculationTime = calculationTime
    }

-- Reaction analysis handler (placeholder implementation)
reactionAnalysisHandler :: ReactionAnalysisRequest -> Handler ReactionAnalysisResponse
reactionAnalysisHandler request = do
  -- Simplified implementation - in practice would use chemalgprog's reaction analysis
  return ReactionAnalysisResponse
    { reactionResponseId = "analyzed-reaction"
    , isBalanced = False  -- Would implement proper balancing check
    , atomConservation = Map.empty
    , feasibilityScore = Nothing
    , mechanismHints = ["Analysis not yet fully implemented"]
    , analysisErrors = [MolADTError "NOT_IMPLEMENTED" "Detailed reaction analysis not yet implemented" Nothing Nothing]
    }

-- Sample molecules handler
samplesHandler :: Handler [MoleculeInfo]
samplesHandler = do
  return
    [ createMoleculeInfo water "water"
    , createMoleculeInfo methane "methane"
    , createMoleculeInfo hydrogen "hydrogen"
    ]

-- Specific sample molecule handler
sampleMoleculeHandler :: Text -> Handler MoleculeInfo
sampleMoleculeHandler moleculeName = do
  case T.toLower moleculeName of
    "water" -> return $ createMoleculeInfo water "water"
    "methane" -> return $ createMoleculeInfo methane "methane"
    "hydrogen" -> return $ createMoleculeInfo hydrogen "hydrogen"
    _ -> throwError err404 { errBody = "Unknown molecule: " <> (fromString $ T.unpack moleculeName) }

-- Proxy for the API (needed by Servant)
molADTAPI :: Proxy MolADTAPI
molADTAPI = Proxy

-- Application combining all endpoints
molADTApp :: Application
molADTApp = serve molADTAPI molADTServer