"use client"

import { useEffect, useState } from "react"
import { Menu } from "lucide-react"
import { Button } from "@/components/ui/button"

interface TopBarProps {
  onMenuClick: () => void
}

interface PriceStats {
  currentPrice: number | null
  priceChange24h: number | null
  priceChangePercent24h: number | null
}

function formatPrice(price: number | null): string {
  if (price === null) return "Loading..."
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(price)
}

function formatPercent(percent: number | null): string {
  if (percent === null) return "Loading..."
  const sign = percent >= 0 ? "+" : ""
  return `${sign}${percent.toFixed(2)}%`
}

export function TopBar({ onMenuClick }: TopBarProps) {
  const [priceStats, setPriceStats] = useState<PriceStats>({
    currentPrice: null,
    priceChange24h: null,
    priceChangePercent24h: null,
  })

  useEffect(() => {
    const fetchPriceStats = async () => {
      try {
        const response = await fetch("/web-app/api/price-stats")
        if (response.ok) {
          const data = await response.json()
          setPriceStats(data)
        }
      } catch (error) {
        console.error("Error fetching price stats:", error)
      }
    }

    // Fetch immediately
    fetchPriceStats()

    // Then fetch every 30 seconds
    const interval = setInterval(fetchPriceStats, 30000)

    return () => clearInterval(interval)
  }, [])

  const isPositive = priceStats.priceChangePercent24h !== null && priceStats.priceChangePercent24h >= 0

  return (
    <header className="sticky top-0 z-30 w-full border-b border-border bg-card">
      <div className="flex h-16 items-center px-6">
        <Button
          variant="ghost"
          size="sm"
          onClick={onMenuClick}
          className="mr-4"
        >
          <Menu className="h-5 w-5" />
        </Button>
        <div className="flex items-center gap-4 flex-1">
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded bg-primary flex items-center justify-center">
              <span className="text-primary-foreground text-sm font-bold">CC</span>
            </div>
            <h1 className="text-xl font-semibold">ClarionChain</h1>
          </div>
          <div className="flex-1 flex items-center justify-end gap-6 text-sm">
            <div className="flex items-center gap-2">
              <span className="text-muted-foreground">BTC:</span>
              <span className="font-mono font-semibold">
                {formatPrice(priceStats.currentPrice)}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-muted-foreground">24h:</span>
              <span
                className={`font-mono font-semibold ${
                  priceStats.priceChangePercent24h === null
                    ? ""
                    : isPositive
                    ? "text-green-500"
                    : "text-red-500"
                }`}
              >
                {formatPercent(priceStats.priceChangePercent24h)}
              </span>
            </div>
          </div>
        </div>
      </div>
    </header>
  )
}
