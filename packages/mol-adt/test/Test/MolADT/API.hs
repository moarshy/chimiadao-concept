{-# LANGUAGE OverloadedStrings #-}

module Test.MolADT.API where

import Test.Tasty
import Test.Tasty.HUnit
import Network.HTTP.Types (hContentType, methodPost)
import Network.Wai.Test (runSession, request, defaultRequest, setPath)
import Data.Aeson (encode)

import MolADT.API (molADTApp)
import MolADT.Types

tests :: TestTree
tests = testGroup "API Tests"
  [ testGroup "HTTP Endpoints"
    [ testCase "Health check endpoint" testHealthEndpoint
    , testCase "Samples endpoint" testSamplesEndpoint
    , testCase "Validate endpoint with empty request" testValidateEmpty
    ]
  ]

testHealthEndpoint :: Assertion
testHealthEndpoint = do
  response <- runSession (request (setPath defaultRequest "/health" )) molADTApp
  -- Basic test that the endpoint responds (detailed testing would check status codes)
  return ()

testSamplesEndpoint :: Assertion
testSamplesEndpoint = do
  response <- runSession (request (setPath defaultRequest "/samples")) molADTApp
  -- Basic test that the endpoint responds
  return ()

testValidateEmpty :: Assertion
testValidateEmpty = do
  let emptyRequest = ValidationRequest Nothing Nothing defaultValidationOptions
  let requestBody = encode emptyRequest
  response <- runSession (request $
    defaultRequest
      { requestMethod = methodPost
      , pathInfo = ["validate"]
      , requestHeaders = [(hContentType, "application/json")]
      , requestBody = requestBody
      }) molADTApp
  -- Basic test that the endpoint responds
  return ()