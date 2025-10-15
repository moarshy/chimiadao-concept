{-# LANGUAGE OverloadedStrings #-}

module MolADT.Reaction where

import qualified Data.Map.Strict as Map
import Data.Map.Strict (Map)
import qualified Data.Text as T
import Data.Text (Text)

-- Import chemalgprog modules
import Reaction (Reaction(..))
import Chem.Molecule (Molecule, atoms, Atom, symbol, attributes)
import Chem.Molecule (AtomicSymbol(..))

-- Import our types
import MolADT.Types (ReactionAnalysisRequest(..), ReactionAnalysisResponse(..), AnalysisType(..), MolADTError(..))

-- Analyze a chemical reaction for balancing and feasibility
analyzeReaction :: ReactionAnalysisRequest -> IO ReactionAnalysisResponse
analyzeReaction request = do
  let rxn = reaction request
      atomBalance = checkAtomBalance (reactants rxn) (products rxn)
      balanced = all (== 0) (Map.elems atomBalance)
      hints = guessMechanismHints rxn
      errors = if balanced then [] else [unbalancedError atomBalance]

  return ReactionAnalysisResponse
    { reactionResponseId = "analyzed-reaction"
    , isBalanced = balanced
    , atomConservation = atomBalance
    , feasibilityScore = Nothing  -- Future enhancement: thermodynamic calculations
    , mechanismHints = hints
    , analysisErrors = errors
    }

-- Check atom balance between reactants and products
-- Returns a map of element symbols to their imbalance (reactants - products)
checkAtomBalance :: [(Double, Molecule)] -> [(Double, Molecule)] -> Map Text Int
checkAtomBalance reactants products =
  let reactantCounts = countWeightedAtoms reactants
      productCounts = countWeightedAtoms products
  in Map.unionWith (-) reactantCounts productCounts

-- Count atoms weighted by stoichiometric coefficients
countWeightedAtoms :: [(Double, Molecule)] -> Map Text Int
countWeightedAtoms molecules =
  Map.unionsWith (+) (map countMolecule molecules)
  where
    countMolecule (coeff, mol) =
      let atomCounts = countAtomTypes mol
      in Map.map (\count -> round (fromIntegral count * coeff)) atomCounts

-- Count atom types in a molecule
countAtomTypes :: Molecule -> Map Text Int
countAtomTypes mol =
  Map.fromListWith (+) [(atomSymbolToText (symbol (attributes atom)), 1) | atom <- Map.elems (atoms mol)]

-- Convert AtomicSymbol to Text
atomSymbolToText :: AtomicSymbol -> Text
atomSymbolToText H  = "H"
atomSymbolToText C  = "C"
atomSymbolToText N  = "N"
atomSymbolToText O  = "O"
atomSymbolToText F  = "F"
atomSymbolToText Cl = "Cl"
atomSymbolToText Br = "Br"
atomSymbolToText I  = "I"
atomSymbolToText S  = "S"
atomSymbolToText P  = "P"
atomSymbolToText sym = T.pack (show sym)

-- Generate mechanism hints based on reaction patterns
guessMechanismHints :: Reaction -> [Text]
guessMechanismHints rxn =
  let reactantMols = map snd (reactants rxn)
      productMols = map snd (products rxn)
      reactantAtoms = concatMap (Map.keys . atoms) reactantMols
      productAtoms = concatMap (Map.keys . atoms) productMols
      atomCountChange = length productAtoms - length reactantAtoms
  in case atomCountChange of
       0 -> ["Possible rearrangement or substitution reaction"]
       n | n > 0 -> ["Possible addition or polymerization reaction"]
       _ -> ["Possible elimination or fragmentation reaction"]

-- Create error for unbalanced reaction
unbalancedError :: Map Text Int -> MolADTError
unbalancedError imbalances =
  let imbalanceList = Map.toList imbalances
      imbalanceText = T.intercalate ", " [elem <> ": " <> T.pack (show count) | (elem, count) <- imbalanceList, count /= 0]
  in MolADTError
       { errorCode = "UNBALANCED_REACTION"
       , errorMessage = "Reaction is not balanced. Atom imbalances: " <> imbalanceText
       , atomContext = Nothing
       , context = Just "REACTION_BALANCING"
       }