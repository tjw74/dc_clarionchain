"use client"

import { useEffect, useState } from "react"
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts"

interface PriceData {
  timestamp: string
  open: number
  high: number
  low: number
  close: number
}

export function PriceModelsChart() {
  const [data, setData] = useState<PriceData[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch("/web-app/api/price-models")
        if (response.ok) {
          const result = await response.json()
          setData(result)
        }
      } catch (error) {
        console.error("Error fetching price models:", error)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  if (loading) {
    return <div className="text-center py-12 text-muted-foreground">Loading price data...</div>
  }

  if (data.length === 0) {
    return <div className="text-center py-12 text-muted-foreground">No price data available</div>
  }

  return (
    <div className="w-full h-[600px]">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis
            dataKey="timestamp"
            stroke="hsl(var(--muted-foreground))"
            tick={{ fill: "hsl(var(--muted-foreground))" }}
          />
          <YAxis
            stroke="hsl(var(--muted-foreground))"
            tick={{ fill: "hsl(var(--muted-foreground))" }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: "var(--radius)",
            }}
          />
          <Legend />
          <Line
            type="monotone"
            dataKey="open"
            stroke="hsl(var(--chart-1))"
            strokeWidth={2}
            dot={false}
            name="Open"
          />
          <Line
            type="monotone"
            dataKey="high"
            stroke="hsl(var(--chart-2))"
            strokeWidth={2}
            dot={false}
            name="High"
          />
          <Line
            type="monotone"
            dataKey="low"
            stroke="hsl(var(--chart-3))"
            strokeWidth={2}
            dot={false}
            name="Low"
          />
          <Line
            type="monotone"
            dataKey="close"
            stroke="hsl(var(--chart-4))"
            strokeWidth={2}
            dot={false}
            name="Close"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
