"use client"

import React, { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
// import { Molecule } from '@/lib/types' // TODO: Use for molecule data structure

interface SimpleChemicalEditorProps {
  onStructureChange?: (smiles: string) => void
  onError?: (error: string) => void
  initialSmiles?: string
  height?: number
  placeholder?: string
}

const commonMolecules = [
  { name: 'Water', smiles: 'O', formula: 'H₂O' },
  { name: 'Methane', smiles: 'C', formula: 'CH₄' },
  { name: 'Ethanol', smiles: 'CCO', formula: 'C₂H₆O' },
  { name: 'Benzene', smiles: 'c1ccccc1', formula: 'C₆H₆' },
  { name: 'Glucose', smiles: 'C(C1C(C(C(C(O1)O)O)O)O)O', formula: 'C₆H₁₂O₆' },
  { name: 'Caffeine', smiles: 'CN1C=NC2=C1C(=O)N(C(=O)N2C)C', formula: 'C₈H₁₀N₄O₂' },
]

export function SimpleChemicalEditor({
  onStructureChange,
  onError,
  initialSmiles = '',
  height = 400,
  placeholder = 'Reactant'
}: SimpleChemicalEditorProps) {
  const [smiles, setSmiles] = useState(initialSmiles)
  const [selectedMolecule, setSelectedMolecule] = useState<string>('')

  const handleSmilesChange = (newSmiles: string) => {
    setSmiles(newSmiles)
    onStructureChange?.(newSmiles)
  }

  const handleTemplateSelect = (templateSmiles: string) => {
    setSelectedMolecule(templateSmiles)
    handleSmilesChange(templateSmiles)
  }

  const validateSmiles = (smilesString: string): boolean => {
    // Basic SMILES validation - check for valid characters
    const validChars = /^[BCNOPSFClBrI\[\]()=#+\-\\/@0-9cnops\.]*$/
    return validChars.test(smilesString)
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newSmiles = e.target.value
    setSmiles(newSmiles)

    if (newSmiles && !validateSmiles(newSmiles)) {
      onError?.('Invalid SMILES notation')
    } else {
      handleSmilesChange(newSmiles)
    }
  }

  const handleClear = () => {
    setSmiles('')
    setSelectedMolecule('')
    onStructureChange?.('')
  }

  return (
    <Card className="w-full">
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>Chemical Structure - {placeholder}</span>
          <Button
            variant="outline"
            size="sm"
            onClick={handleClear}
          >
            Clear
          </Button>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* SMILES Input */}
        <div>
          <label className="block text-sm font-medium mb-2">
            SMILES Notation:
          </label>
          <textarea
            value={smiles}
            onChange={handleInputChange}
            className="w-full p-3 border border-border rounded-md font-mono text-sm resize-none"
            rows={3}
            placeholder="Enter SMILES notation (e.g., CCO for ethanol)"
          />
        </div>

        {/* Molecule Templates */}
        <div>
          <label className="block text-sm font-medium mb-2">
            Common Molecules:
          </label>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
            {commonMolecules.map((molecule) => (
              <Button
                key={molecule.smiles}
                variant={selectedMolecule === molecule.smiles ? "default" : "outline"}
                size="sm"
                onClick={() => handleTemplateSelect(molecule.smiles)}
                className="h-auto py-2 px-3"
              >
                <div className="text-center">
                  <div className="font-medium text-xs">{molecule.name}</div>
                  <div className="text-xs text-muted-foreground chemical-formula">
                    {molecule.formula}
                  </div>
                </div>
              </Button>
            ))}
          </div>
        </div>

        {/* Visual Representation Placeholder */}
        <div
          className="molecule-canvas border-2 border-dashed border-border bg-muted/30 rounded-lg flex items-center justify-center"
          style={{ height: `${height * 0.6}px` }}
        >
          {smiles ? (
            <div className="text-center space-y-2">
              <div className="text-2xl">🧪</div>
              <div className="text-sm font-medium">Structure: {smiles}</div>
              <div className="text-xs text-muted-foreground">
                Visual representation coming soon
              </div>
            </div>
          ) : (
            <div className="text-center space-y-2">
              <div className="text-4xl opacity-50">⚗️</div>
              <div className="text-sm text-muted-foreground">
                Enter SMILES or select a template
              </div>
            </div>
          )}
        </div>

        {/* Structure Info */}
        {smiles && (
          <div className="bg-muted/50 rounded-lg p-3 space-y-2">
            <div className="text-sm font-medium">Structure Information:</div>
            <div className="text-xs space-y-1">
              <div>SMILES: <code className="bg-background px-1 rounded">{smiles}</code></div>
              <div>Length: {smiles.length} characters</div>
              <div className="text-muted-foreground">
                Ready for validation
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}