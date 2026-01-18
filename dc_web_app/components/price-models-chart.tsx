"use client"

import { useEffect, useState, useMemo } from "react"
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts"

interface PriceData {
  timestamp: string
  close: number | null
  realized_price: number | null
  true_market_mean: number | null
  vaulted_price: number | null
}

function formatCurrency(value: number): string {
  if (value >= 1000000) {
    return `$${(value / 1000000).toFixed(1)}M`
  } else if (value >= 1000) {
    return `$${(value / 1000).toFixed(0)}K`
  } else if (value >= 1) {
    return `$${value.toFixed(1)}`
  }
  return `$${value.toFixed(2)}`
}

export function PriceModelsChart() {
  const [data, setData] = useState<PriceData[]>([])
  const [loading, setLoading] = useState(true)
  const [timeRange, setTimeRange] = useState<[number, number]>([35, 100]) // Percentage range [start, end] - shows last 65% by default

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

  // Filter data based on time range
  const filteredData = useMemo(() => {
    if (data.length === 0) return []
    const startIndex = Math.floor((timeRange[0] / 100) * data.length)
    const endIndex = Math.ceil((timeRange[1] / 100) * data.length)
    return data.slice(startIndex, endIndex)
  }, [data, timeRange])

  // Transform data to log base 2 space for display and calculate domain
  const { transformedData, yAxisDomain } = useMemo(() => {
    const transformed = filteredData.map((d) => ({
      timestamp: d.timestamp,
      close: d.close && d.close > 0 ? Math.log2(d.close) : null,
      realized_price: d.realized_price && d.realized_price > 0 ? Math.log2(d.realized_price) : null,
      true_market_mean: d.true_market_mean && d.true_market_mean > 0 ? Math.log2(d.true_market_mean) : null,
      vaulted_price: d.vaulted_price && d.vaulted_price > 0 ? Math.log2(d.vaulted_price) : null,
    }))

    // Calculate min and max from all log-transformed values
    const allValues = transformed.flatMap((d) => [
      d.close,
      d.realized_price,
      d.true_market_mean,
      d.vaulted_price,
    ]).filter((v): v is number => v !== null && isFinite(v) && !isNaN(v))

    if (allValues.length === 0) {
      return { transformedData: transformed, yAxisDomain: [0, 1] }
    }

    const minValue = Math.min(...allValues)
    const maxValue = Math.max(...allValues)
    
    // Add padding to domain (5% on each side)
    const padding = (maxValue - minValue) * 0.05
    const domain = [minValue - padding, maxValue + padding]

    return { transformedData: transformed, yAxisDomain: domain }
  }, [filteredData])

  // Custom tick formatter that converts log2 values back to original scale
  const log2TickFormatter = (value: number) => {
    const originalValue = Math.pow(2, value)
    return formatCurrency(originalValue)
  }

  // Custom tooltip formatter
  const tooltipFormatter = (value: number) => {
    if (value === null || value === undefined) return "N/A"
    const originalValue = Math.pow(2, value)
    return formatCurrency(originalValue)
  }

  // Format X-axis date to show year and month
  const formatXAxisDate = (tickItem: string) => {
    const date = new Date(tickItem)
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    return `${year}-${month}`
  }

  // Format tooltip label (timestamp) to show year, month, and day
  const formatTooltipLabel = (label: string) => {
    const date = new Date(label)
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    return `${year}-${month}-${day}`
  }

  if (loading) {
    return <div className="text-center py-12 text-muted-foreground">Loading price data...</div>
  }

  if (data.length === 0) {
    return <div className="text-center py-12 text-muted-foreground">No price data available</div>
  }

  // Time range slider handlers
  const handleSliderChange = (index: 0 | 1, value: number) => {
    const newRange: [number, number] = [...timeRange]
    newRange[index] = Math.max(0, Math.min(100, value))
    
    // Ensure start <= end
    if (index === 0 && newRange[0] > newRange[1]) {
      newRange[1] = newRange[0]
    } else if (index === 1 && newRange[1] < newRange[0]) {
      newRange[0] = newRange[1]
    }
    
    setTimeRange(newRange)
  }

  const handleMouseDown = (index: 0 | 1, e: React.MouseEvent<HTMLDivElement>) => {
    e.preventDefault()
    const slider = e.currentTarget.parentElement
    if (!slider) return

    const handleMouseMove = (e: MouseEvent) => {
      const rect = slider.getBoundingClientRect()
      const percent = ((e.clientX - rect.left) / rect.width) * 100
      handleSliderChange(index, percent)
    }

    const handleMouseUp = () => {
      document.removeEventListener('mousemove', handleMouseMove)
      document.removeEventListener('mouseup', handleMouseUp)
    }

    document.addEventListener('mousemove', handleMouseMove)
    document.addEventListener('mouseup', handleMouseUp)
  }

  return (
    <div className="w-full space-y-4">
      <div className="w-full h-[600px]">
        <ResponsiveContainer width="100%" height="100%">
        <LineChart data={transformedData}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis
            dataKey="timestamp"
            stroke="hsl(var(--muted-foreground))"
            tick={{ fill: "hsl(var(--muted-foreground))" }}
            tickFormatter={formatXAxisDate}
            interval="preserveStartEnd"
            minTickGap={60}
          />
          <YAxis
            yAxisId="price"
            orientation="right"
            stroke="hsl(var(--muted-foreground))"
            tick={{ fill: "hsl(var(--muted-foreground))" }}
            tickFormatter={log2TickFormatter}
            domain={yAxisDomain}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: "var(--radius)",
            }}
            formatter={tooltipFormatter}
            labelFormatter={formatTooltipLabel}
          />
          <Legend />
          <Line
            yAxisId="price"
            type="monotone"
            dataKey="close"
            stroke="hsl(var(--chart-1))"
            strokeWidth={2}
            dot={false}
            name="Price Close"
          />
          <Line
            yAxisId="price"
            type="monotone"
            dataKey="realized_price"
            stroke="hsl(var(--chart-2))"
            strokeWidth={2}
            dot={false}
            name="Realized Price"
          />
          <Line
            yAxisId="price"
            type="monotone"
            dataKey="true_market_mean"
            stroke="hsl(var(--chart-3))"
            strokeWidth={2}
            dot={false}
            name="True Market Mean"
          />
          <Line
            yAxisId="price"
            type="monotone"
            dataKey="vaulted_price"
            stroke="hsl(var(--chart-4))"
            strokeWidth={2}
            dot={false}
            name="Vaulted Price"
          />
        </LineChart>
      </ResponsiveContainer>
      </div>
      
      {/* Time Range Slider */}
      <div className="relative w-full h-2">
        <div className="absolute w-full h-0.5 bg-gray-600 top-1/2 -translate-y-1/2"></div>
        <div
          className="absolute h-4 w-4 bg-white rounded-full cursor-pointer top-1/2 -translate-y-1/2 -translate-x-1/2 z-10"
          style={{ left: `${timeRange[0]}%` }}
          onMouseDown={(e) => handleMouseDown(0, e)}
        ></div>
        <div
          className="absolute h-4 w-4 bg-white rounded-full cursor-pointer top-1/2 -translate-y-1/2 -translate-x-1/2 z-10"
          style={{ left: `${timeRange[1]}%` }}
          onMouseDown={(e) => handleMouseDown(1, e)}
        ></div>
      </div>
    </div>
  )
}
