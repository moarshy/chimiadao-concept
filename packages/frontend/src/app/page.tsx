import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import Link from "next/link"

export default function Home() {
  return (
    <div className="space-y-12">
      {/* Hero Section */}
      <section className="text-center space-y-6">
        <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
          On-Chain Verifiable{" "}
          <span className="text-cardano">Chemistry</span>
        </h1>
        <p className="mx-auto max-w-2xl text-lg text-muted-foreground">
          The first decentralized science platform for transparent, reproducible chemical synthesis validation through blockchain technology on Cardano.
        </p>
        <div className="flex flex-col sm:flex-row gap-4 justify-center">
          <Button size="lg" asChild>
            <Link href="/submit">
              Submit Reaction
            </Link>
          </Button>
          <Button variant="outline" size="lg" asChild>
            <Link href="/reactions">
              Browse Reactions
            </Link>
          </Button>
        </div>
      </section>

      {/* Features Grid */}
      <section className="grid gap-8 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              🧪 Chemical Drawing
            </CardTitle>
            <CardDescription>
              Professional molecular structure editor with real-time validation
            </CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Draw complex organic molecules using industry-standard tools with live validation feedback and SMILES export.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              ⚡ Blockchain Verification
            </CardTitle>
            <CardDescription>
              Cardano-powered transparent validation and proof storage
            </CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Every reaction is validated through Plutus smart contracts and permanently recorded on the Cardano blockchain.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              🔬 Type-Safe Science
            </CardTitle>
            <CardDescription>
              Haskell-powered molecular validation with formal verification
            </CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Advanced molecular validation using Algebraic Data Types ensures correctness at compile-time.
            </p>
          </CardContent>
        </Card>
      </section>

      {/* Stats Section */}
      <section className="grid gap-8 md:grid-cols-4 text-center">
        <div>
          <div className="text-3xl font-bold text-cardano">0</div>
          <div className="text-sm text-muted-foreground">Reactions Validated</div>
        </div>
        <div>
          <div className="text-3xl font-bold text-cardano">0</div>
          <div className="text-sm text-muted-foreground">Researchers</div>
        </div>
        <div>
          <div className="text-3xl font-bold text-cardano">₳100k</div>
          <div className="text-sm text-muted-foreground">Catalyst Funding</div>
        </div>
        <div>
          <div className="text-3xl font-bold text-cardano">100%</div>
          <div className="text-sm text-muted-foreground">Open Source</div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="text-center space-y-6 bg-muted/50 rounded-lg p-8">
        <h2 className="text-3xl font-bold">
          Ready to Revolutionize Chemistry?
        </h2>
        <p className="mx-auto max-w-2xl text-muted-foreground">
          Join the future of scientific research with transparent, verifiable chemical data on the blockchain.
        </p>
        <div className="flex flex-col sm:flex-row gap-4 justify-center">
          <Button variant="cardano" size="lg" asChild>
            <Link href="/dashboard">
              Get Started
            </Link>
          </Button>
          <Button variant="outline" size="lg" asChild>
            <a href="https://github.com/chimiadao" target="_blank" rel="noopener noreferrer">
              View on GitHub
            </a>
          </Button>
        </div>
      </section>
    </div>
  )
}
