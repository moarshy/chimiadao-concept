"use client"

import React from 'react'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

interface MainLayoutProps {
  children: React.ReactNode
  className?: string
}

const navigation = [
  { name: 'Dashboard', href: '/dashboard' },
  { name: 'Submit Reaction', href: '/submit' },
  { name: 'Browse Reactions', href: '/reactions' },
  { name: 'About', href: '/about' },
]

export function MainLayout({ children, className }: MainLayoutProps) {
  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-background">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex h-16 items-center justify-between">
            {/* Logo and title */}
            <div className="flex items-center space-x-4">
              <Link href="/" className="flex items-center space-x-2">
                <div className="h-8 w-8 rounded-lg bg-cardano flex items-center justify-center">
                  <span className="text-white font-bold text-sm">C</span>
                </div>
                <span className="text-xl font-bold text-foreground">
                  ChimiaDAO
                </span>
              </Link>
              <span className="text-sm text-muted-foreground hidden sm:block">
                On-Chain Verifiable Chemistry
              </span>
            </div>

            {/* Navigation */}
            <nav className="hidden md:flex items-center space-x-1">
              {navigation.map((item) => (
                <Button
                  key={item.name}
                  variant="ghost"
                  asChild
                >
                  <Link href={item.href}>
                    {item.name}
                  </Link>
                </Button>
              ))}
            </nav>

            {/* Wallet connection */}
            <div className="flex items-center space-x-4">
              <Button variant="cardano" size="sm">
                Connect Wallet
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className={cn("mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8", className)}>
        {children}
      </main>

      {/* Footer */}
      <footer className="border-t border-border bg-muted/50">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex flex-col md:flex-row justify-between items-center space-y-4 md:space-y-0">
            <div className="text-sm text-muted-foreground">
              © 2024 ChimiaDAO. Part of Cardano Catalyst Fund.
            </div>
            <div className="flex items-center space-x-6 text-sm">
              <a
                href="https://github.com/chimiadao"
                className="text-muted-foreground hover:text-foreground"
              >
                GitHub
              </a>
              <a
                href="/docs"
                className="text-muted-foreground hover:text-foreground"
              >
                Documentation
              </a>
              <a
                href="/api/health"
                className="text-muted-foreground hover:text-foreground"
              >
                Status
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  )
}