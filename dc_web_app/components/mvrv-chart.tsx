"use client"

import { useEffect, useState } from "react"
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceLine } from "recharts"

interface MVRVData {
  timestamp: string
  mvrv_ratio: number
  zscore_2yr: number | null
  zscore_4yr: number | null
  zscore_full: number | null
}

export function MVRVChart() {
  const [data, setData] = useState<MVRVData[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch("/web-app/api/mvrv")
        if (response.ok) {
          const result = await response.json()
          setData(result)
        }
      } catch (error) {
        console.error("Error fetching MVRV data:", error)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  if (loading) {
    return <div className="text-center py-12 text-muted-foreground">Loading MVRV data...</div>
  }

  if (data.length === 0) {
    return <div className="text-center py-12 text-muted-foreground">No MVRV data available</div>
  }

  return (
    <div className="space-y-8">
      <div className="w-full h-[600px]">
        <h2 className="text-xl font-semibold mb-4">MVRV Ratio</h2>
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
              dataKey="mvrv_ratio"
              stroke="hsl(var(--primary))"
              strokeWidth={2}
              dot={false}
              name="MVRV Ratio"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="w-full h-[400px]">
        <h2 className="text-xl font-semibold mb-4">MVRV Z-Score</h2>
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
            <ReferenceLine y={0} stroke="white" strokeDasharray="3 3" />
            <Line
              type="monotone"
              dataKey="zscore_2yr"
              stroke="hsl(var(--chart-1))"
              strokeWidth={2}
              dot={false}
              name="Z-Score (2-Year)"
            />
            <Line
              type="monotone"
              dataKey="zscore_4yr"
              stroke="hsl(var(--chart-2))"
              strokeWidth={2}
              dot={false}
              name="Z-Score (4-Year)"
            />
            <Line
              type="monotone"
              dataKey="zscore_full"
              stroke="hsl(var(--chart-3))"
              strokeWidth={2}
              dot={false}
              name="Z-Score (Full History)"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
