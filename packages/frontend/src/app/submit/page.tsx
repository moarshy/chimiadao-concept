"use client"

import { useState } from 'react'
import { SimpleChemicalEditor } from '@/components/chemical/simple-chemical-editor'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'

export default function SubmitReactionPage() {
  const [reactantSmiles, setReactantSmiles] = useState('')
  const [productSmiles, setProductSmiles] = useState('')
  const [validationStatus, setValidationStatus] = useState<'idle' | 'validating' | 'success' | 'error'>('idle')

  const handleReactantChange = (smiles: string) => {
    setReactantSmiles(smiles)
    console.log('Reactant SMILES:', smiles)
  }

  const handleProductChange = (smiles: string) => {
    setProductSmiles(smiles)
    console.log('Product SMILES:', smiles)
  }

  const handleValidate = async () => {
    if (!reactantSmiles || !productSmiles) {
      alert('Please draw both reactant and product structures')
      return
    }

    setValidationStatus('validating')

    // Simulate validation
    await new Promise(resolve => setTimeout(resolve, 2000))

    setValidationStatus('success')
  }

  const handleSubmit = async () => {
    // This would submit to the actual API
    console.log('Submitting reaction:', { reactantSmiles, productSmiles })
    alert('Reaction submitted! (This is a demo)')
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Submit Chemical Reaction</h1>
        <p className="text-muted-foreground mt-2">
          Draw your reactants and products, then validate and submit your reaction to the blockchain.
        </p>
      </div>

      {/* Reactants Section */}
      <Card>
        <CardHeader>
          <CardTitle>Reactants</CardTitle>
          <CardDescription>
            Draw the starting materials for your reaction
          </CardDescription>
        </CardHeader>
        <CardContent>
          <SimpleChemicalEditor
            onStructureChange={handleReactantChange}
            onError={(error) => console.error('Reactant editor error:', error)}
            height={300}
            placeholder="Reactant"
          />
        </CardContent>
      </Card>

      {/* Products Section */}
      <Card>
        <CardHeader>
          <CardTitle>Products</CardTitle>
          <CardDescription>
            Draw the products formed in your reaction
          </CardDescription>
        </CardHeader>
        <CardContent>
          <SimpleChemicalEditor
            onStructureChange={handleProductChange}
            onError={(error) => console.error('Product editor error:', error)}
            height={300}
            placeholder="Product"
          />
        </CardContent>
      </Card>

      {/* Current SMILES Display */}
      <Card>
        <CardHeader>
          <CardTitle>Current Structures</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">Reactant SMILES:</label>
              <code className="block mt-1 p-2 bg-muted rounded text-sm">
                {reactantSmiles || 'No structure drawn'}
              </code>
            </div>
            <div>
              <label className="text-sm font-medium">Product SMILES:</label>
              <code className="block mt-1 p-2 bg-muted rounded text-sm">
                {productSmiles || 'No structure drawn'}
              </code>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Action Buttons */}
      <div className="flex space-x-4">
        <Button
          onClick={handleValidate}
          disabled={!reactantSmiles || !productSmiles || validationStatus === 'validating'}
          variant="outline"
        >
          {validationStatus === 'validating' ? 'Validating...' : 'Validate Reaction'}
        </Button>

        <Button
          onClick={handleSubmit}
          disabled={validationStatus !== 'success'}
          variant="cardano"
        >
          Submit to Blockchain
        </Button>
      </div>

      {/* Validation Status */}
      {validationStatus === 'success' && (
        <Card className="border-success">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2 text-success">
              <div className="w-2 h-2 rounded-full bg-success"></div>
              <span className="font-medium">Reaction validated successfully!</span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}