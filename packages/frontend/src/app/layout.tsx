import type { Metadata } from "next"
import { Inter } from "next/font/google"
import "./globals.css"
import { MainLayout } from "@/components/layouts/main-layout"
import { QueryProvider } from "@/lib/providers/query-provider"

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
})

export const metadata: Metadata = {
  title: "ChimiaDAO - On-Chain Verifiable Chemistry",
  description: "Decentralized science platform for transparent chemical synthesis validation on Cardano blockchain",
  keywords: ["chemistry", "blockchain", "cardano", "defi", "science", "molecular", "validation"],
  authors: [{ name: "ChimiaDAO Team" }],
  openGraph: {
    title: "ChimiaDAO - On-Chain Verifiable Chemistry",
    description: "Decentralized science platform for transparent chemical synthesis validation on Cardano blockchain",
    type: "website",
  },
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans antialiased`}>
        <QueryProvider>
          <MainLayout>
            {children}
          </MainLayout>
        </QueryProvider>
      </body>
    </html>
  )
}
