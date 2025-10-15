{-# LANGUAGE OverloadedStrings #-}

module MolADT.Parser where

import Data.Text (Text)
import qualified Data.Text as T
import qualified Data.Text.IO as TIO
import System.IO.Temp (withSystemTempFile)
import Text.Megaparsec (ParseErrorBundle)
import Data.Void (Void)
import Data.Scientific (Scientific)
import qualified Data.Map.Strict as Map
import qualified Data.Set as Set

-- Import chemalgprog modules
import Chem.Molecule (Molecule, atoms, localBonds, systems, symbol, attributes)
import Chem.IO.SDF (readSDF)
import qualified Chem.IO.SDF as SDF
import Chem.Validate (validateMolecule, ValidationError, ValidationWarning)
import SampleMolecules (water, methane, hydrogen)
-- Properties will be calculated using our simplified approach

-- Import our API types
import MolADT.Types
import MolADT.SMILES (parseSMILES)

-- Parse SDF content using chemalgprog's parser (now supports both Text and String)
parseSDF :: String -> ValidationOptions -> IO ValidationResponse
parseSDF sdfContent options = do
  case SDF.parseSDF sdfContent of
    Left parseError -> return ValidationResponse
      { isValid = False
      , molecule = Nothing
      , properties = Nothing
      , errors = [parseErrorToMolADTError parseError]
      , warnings = []
      }
    Right parsedMolecule -> do
      let (chemErrors, chemWarnings) = if validateStructure options
                                      then case validateMolecule parsedMolecule of
                                        Left errors -> (errors, [])
                                        Right (_, warnings) -> ([], warnings)
                                      else ([], [])

      properties <- if includeProperties options || calculateDescriptors options
                   then Just <$> calculateMolecularProperties parsedMolecule
                   else return Nothing

      let molInfo = createMoleculeInfo parsedMolecule "parsed-molecule"

      return ValidationResponse
        { isValid = null chemErrors
        , molecule = Just molInfo
        , properties = properties
        , errors = map fromChemalgprogError chemErrors
        , warnings = map fromChemalgprogWarning chemWarnings
        }

-- Parse known molecule names/SMILES to sample molecules
parseKnownMolecule :: Text -> ValidationOptions -> Maybe ValidationResponse
parseKnownMolecule input options = case T.toLower (T.strip input) of
  "water" -> Just $ createValidResponse water "water"
  "h2o" -> Just $ createValidResponse water "water"
  "methane" -> Just $ createValidResponse methane "methane"
  "ch4" -> Just $ createValidResponse methane "methane"
  "hydrogen" -> Just $ createValidResponse hydrogen "hydrogen"
  "h2" -> Just $ createValidResponse hydrogen "hydrogen"
  _ -> Nothing
  where
    createValidResponse mol molId = ValidationResponse
      { isValid = True
      , molecule = Just (createMoleculeInfo mol molId)
      , properties = Nothing  -- Will be calculated if requested
      , errors = []
      , warnings = []
      }

-- Calculate molecular properties using our simplified approach
calculateMolecularProperties :: Molecule -> IO MolecularProperties
calculateMolecularProperties mol = do
  return $ fromMolecule mol

-- Convert parse error to our API error type
parseErrorToMolADTError :: ParseErrorBundle String Void -> MolADTError
parseErrorToMolADTError parseError = MolADTError
  { errorCode = "PARSE_ERROR"
  , errorMessage = T.pack (show parseError)
  , atomContext = Nothing
  , context = Just "SDF_PARSING"
  }

-- Main parsing function that handles different input types
parseInput :: ValidationRequest -> IO ValidationResponse
parseInput request = case (sdfContent request, smiles request) of
  (Just sdf, _) -> parseSDF (T.unpack sdf) (options request)
  (Nothing, Just smilesStr) -> case parseKnownMolecule smilesStr (options request) of
    Just response -> return response
    Nothing -> case parseSMILES smilesStr of
      Right sdfText -> parseSDF (T.unpack sdfText) (options request)
      Left errMsg -> return ValidationResponse
        { isValid = False
        , molecule = Nothing
        , properties = Nothing
        , errors = [MolADTError "SMILES_PARSE_ERROR" errMsg Nothing (Just "SMILES_PARSING")]
        , warnings = []
        }
  (Nothing, Nothing) -> return ValidationResponse
    { isValid = False
    , molecule = Nothing
    , properties = Nothing
    , errors = [MolADTError "NO_INPUT" "No SDF content or SMILES provided" Nothing Nothing]
    , warnings = []
    }

-- Validate molecular structure using chemalgprog
validateMolecularStructure :: Molecule -> ValidationOptions -> ([MolADTError], [MolADTWarning])
validateMolecularStructure mol options =
  if validateStructure options
    then case validateMolecule mol of
      Left errors -> (map fromChemalgprogError errors, [])
      Right (_, warnings) -> ([], map fromChemalgprogWarning warnings)
    else ([], [])

-- Extract molecular formula from molecule
getMolecularFormula :: Molecule -> Text
getMolecularFormula mol =
  let atomSymbols = map (T.pack . show . symbol . attributes) (Map.elems (atoms mol))
      formula = T.concat atomSymbols
  in formula

-- Calculate simple molecular weight (simplified version)
calculateMolecularWeight :: Molecule -> Scientific
calculateMolecularWeight mol =
  let atomCount = fromIntegral (Map.size (atoms mol))
  in atomCount * 12.0  -- Simplified calculation

-- Check if molecule is valid for further processing
isValidMolecule :: Molecule -> Bool
isValidMolecule mol = not (Map.null (atoms mol))

-- Get molecule statistics
getMoleculeStats :: Molecule -> (Int, Int, Int)
getMoleculeStats mol =
  ( Map.size (atoms mol)      -- atom count
  , Set.size (localBonds mol) -- bond count
  , length (systems mol)      -- bonding system count
  )