{-# LANGUAGE OverloadedStrings #-}

module Test.PlutusValidator.API (apiTests) where

import Test.Tasty
import Test.Tasty.HUnit

-- Placeholder API tests
apiTests :: TestTree
apiTests = testGroup "API Tests"
  [ testCase "API placeholder test" $
      True @?= True  -- Placeholder until API is fully implemented
  ]