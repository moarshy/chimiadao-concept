"use client"

import React, { useEffect, useRef, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Molecule } from '@/lib/types'

interface MoleculeViewerProps {
  molecule: Molecule
  width?: number
  height?: number
  interactive?: boolean
  showDetails?: boolean
}

export function MoleculeViewer({
  molecule,
  width = 300,
  height = 200,
  // interactive = false, // TODO: Implement interactive features
  showDetails = true
}: MoleculeViewerProps) {
  const viewerRef = useRef<HTMLDivElement>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const renderMolecule = async () => {
      if (!molecule.smiles || !viewerRef.current) return

      try {
        setIsLoading(true)
        setError(null)

        // For now, we'll use a simple SVG rendering
        // In a full implementation, this would use Ketcher's rendering capabilities
        const svg = await generateMoleculeSVG(molecule.smiles, width, height)
        viewerRef.current.innerHTML = svg

      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Failed to render molecule'
        setError(errorMessage)
      } finally {
        setIsLoading(false)
      }
    }

    renderMolecule()
  }, [molecule.smiles, width, height])

  const handleExportSVG = () => {
    if (viewerRef.current) {
      const svg = viewerRef.current.innerHTML
      const blob = new Blob([svg], { type: 'image/svg+xml' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${molecule.name || molecule.id}.svg`
      a.click()
      URL.revokeObjectURL(url)
    }
  }

  if (error) {
    return (
      <Card className="w-full">
        <CardContent className="flex items-center justify-center h-32">
          <p className="text-error text-sm">{error}</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="w-full">
      {showDetails && (
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-sm">{molecule.name || 'Unknown Molecule'}</CardTitle>
            <Button
              variant="outline"
              size="sm"
              onClick={handleExportSVG}
              disabled={isLoading}
            >
              Export SVG
            </Button>
          </div>
        </CardHeader>
      )}
      <CardContent>
        <div
          ref={viewerRef}
          className={`molecule-canvas ${isLoading ? 'ketcher-loading' : ''}`}
          style={{
            width: `${width}px`,
            height: `${height}px`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            backgroundColor: 'white',
            borderRadius: '0.375rem'
          }}
        >
          {isLoading && (
            <div className="flex items-center justify-center">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-cardano"></div>
            </div>
          )}
        </div>

        {showDetails && (
          <div className="mt-4 space-y-2 text-sm">
            {molecule.formula && (
              <div className="flex justify-between">
                <span className="text-muted-foreground">Formula:</span>
                <span className="chemical-formula">{molecule.formula}</span>
              </div>
            )}
            {molecule.molecularWeight && (
              <div className="flex justify-between">
                <span className="text-muted-foreground">Mol. Weight:</span>
                <span>{molecule.molecularWeight.toFixed(2)} g/mol</span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-muted-foreground">SMILES:</span>
              <code className="text-xs bg-muted px-1 rounded max-w-xs truncate">
                {molecule.smiles}
              </code>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

// Placeholder function for generating molecule SVG
// In a real implementation, this would use RDKit-JS or Ketcher's rendering
async function generateMoleculeSVG(smiles: string, width: number, height: number): Promise<string> {
  // This is a placeholder - in production you would use a proper chemical rendering library
  return `
    <svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">
      <rect width="100%" height="100%" fill="white" stroke="#e4e4e7" stroke-width="1" rx="6"/>
      <text x="50%" y="50%" text-anchor="middle" dominant-baseline="middle"
            font-family="monospace" font-size="12" fill="#666">
        ${smiles.length > 20 ? smiles.substring(0, 20) + '...' : smiles}
      </text>
      <text x="50%" y="70%" text-anchor="middle" dominant-baseline="middle"
            font-family="sans-serif" font-size="10" fill="#999">
        Chemical Structure
      </text>
    </svg>
  `
}