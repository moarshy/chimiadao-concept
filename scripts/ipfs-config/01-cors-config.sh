#!/bin/sh
# IPFS CORS Configuration for ChimiaDAO Development

set -e

echo "Configuring IPFS CORS settings for ChimiaDAO development..."

# Configure CORS settings for local development
# Note: ipfs config works directly on the config file, no daemon needed
ipfs config --json API.HTTPHeaders.Access-Control-Allow-Origin '["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8000", "http://127.0.0.1:8000"]'
ipfs config --json API.HTTPHeaders.Access-Control-Allow-Methods '["PUT", "POST", "GET"]'
ipfs config --json API.HTTPHeaders.Access-Control-Allow-Headers '["Authorization"]'
ipfs config --json API.HTTPHeaders.Access-Control-Expose-Headers '["Location"]'
ipfs config --json API.HTTPHeaders.Access-Control-Allow-Credentials '["true"]'

# Configure gateway settings
ipfs config --json Gateway.HTTPHeaders.Access-Control-Allow-Origin '["*"]'
ipfs config --json Gateway.HTTPHeaders.Access-Control-Allow-Methods '["GET"]'

# Enable experimental features for better performance
ipfs config --json Experimental.FilestoreEnabled true
ipfs config --json Experimental.Libp2pStreamMounting true

# Set resource limits for development
ipfs config --json Swarm.ResourceMgr.Enabled false

echo "IPFS configuration completed for ChimiaDAO development"