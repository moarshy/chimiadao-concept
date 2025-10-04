import { NextResponse } from 'next/server'

export async function GET() {
  const healthCheck = {
    status: 'healthy',
    timestamp: new Date().toISOString(),
    service: 'nextjs-frontend',
    version: process.env.npm_package_version || '0.1.0',
    environment: process.env.NODE_ENV || 'development',
    dependencies: {
      api_backend: process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000',
      ipfs_gateway: process.env.NEXT_PUBLIC_IPFS_GATEWAY || 'http://localhost:5001',
      cardano_network: process.env.NEXT_PUBLIC_CARDANO_NETWORK || 'testnet'
    }
  }

  return NextResponse.json(healthCheck, { status: 200 })
}