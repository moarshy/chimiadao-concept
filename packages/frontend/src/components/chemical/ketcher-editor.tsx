"use client"

import React, { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

interface KetcherEditorProps {
  onStructureChange?: (smiles: string) => void
  onError?: (error: string) => void
  initialSmiles?: string
  height?: number
  width?: number
}

export function KetcherEditor({
  onStructureChange,
  onError,
  initialSmiles = '',
  height = 400,
  width = 800
}: KetcherEditorProps) {
  const ketcherRef = useRef<HTMLDivElement>(null)
  const [ketcher, setKetcher] = useState<unknown>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadKetcher = async () => {
      try {
        setIsLoading(true)

        // Dynamic import of Ketcher to avoid SSR issues
        // TODO: Fix Ketcher import and initialization
        // const { Ketcher } = await import('ketcher-react')
        throw new Error('Ketcher integration not yet implemented')

        // TODO: Uncomment and fix when Ketcher is properly configured
        /*
        if (ketcherRef.current) {
          // Initialize Ketcher
          const ketcherInstance = new Ketcher({
            element: ketcherRef.current,
            staticResourcesUrl: '/ketcher',
            structServiceProvider: {
              mode: 'standalone',
            },
            buttons: [
              'layout',
              'clean',
              'arom',
              'dearom',
              'cip',
              'check',
              'analyse',
              'miew',
              'settings'
            ],
            errorHandler: (message: string) => {
              setError(message)
              onError?.(message)
            }
          })

          await ketcherInstance.init()
          setKetcher(ketcherInstance)

          // Load initial structure if provided
          if (initialSmiles) {
            try {
              await ketcherInstance.setMolecule(initialSmiles)
            } catch (err) {
              console.warn('Failed to load initial SMILES:', err)
            }
          }

          // Set up change listener
          ketcherInstance.addEventListener('change', async () => {
            try {
              const smiles = await ketcherInstance.getSmiles()
              onStructureChange?.(smiles)
            } catch (err) {
              console.warn('Failed to get SMILES:', err)
            }
          })
        }
        */
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Failed to load Ketcher'
        setError(errorMessage)
        onError?.(errorMessage)
      } finally {
        setIsLoading(false)
      }
    }

    loadKetcher()

    return () => {
      if (ketcher) {
        try {
          // eslint-disable-next-line @typescript-eslint/no-explicit-any
          ;(ketcher as any).destroy()
        } catch (err) {
          console.warn('Error destroying Ketcher:', err)
        }
      }
    }
  }, []) // Dependencies intentionally omitted for component initialization

  const handleClear = async () => {
    if (ketcher) {
      try {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        await (ketcher as any).clear()
        onStructureChange?.('')
      } catch (err) {
        console.error('Failed to clear structure:', err)
      }
    }
  }

  const handleGetSmiles = async () => {
    if (ketcher) {
      try {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const smiles = await (ketcher as any).getSmiles()
        console.log('Current SMILES:', smiles)
        return smiles
      } catch (err) {
        console.error('Failed to get SMILES:', err)
        return null
      }
    }
  }

  if (error) {
    return (
      <Card className="w-full">
        <CardHeader>
          <CardTitle className="text-error">Chemical Editor Error</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center space-y-4">
            <p className="text-muted-foreground">{error}</p>
            <Button onClick={() => window.location.reload()}>
              Reload Editor
            </Button>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="w-full">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Chemical Structure Editor</CardTitle>
          <div className="flex items-center space-x-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleClear}
              disabled={isLoading}
            >
              Clear
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={handleGetSmiles}
              disabled={isLoading}
            >
              Get SMILES
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div
          ref={ketcherRef}
          className={`molecule-canvas ${isLoading ? 'ketcher-loading' : ''}`}
          style={{
            width: `${width}px`,
            height: `${height}px`,
            minHeight: '400px',
            backgroundColor: 'white',
            borderRadius: '0.375rem'
          }}
        >
          {isLoading && (
            <div className="flex items-center justify-center h-full">
              <div className="text-center space-y-2">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-cardano mx-auto"></div>
                <p className="text-sm text-muted-foreground">Loading chemical editor...</p>
              </div>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}