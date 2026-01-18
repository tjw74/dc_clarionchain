import { NextResponse } from "next/server"
import pool from "@/lib/db"

export async function GET() {
  try {
    const result = await pool.query(`
      SELECT
        pc.date::timestamp as timestamp,
        po.value as open,
        ph.value as high,
        pl.value as low,
        pc.value as close
      FROM metric_price_close pc
      JOIN metric_price_open po ON pc.date = po.date
      JOIN metric_price_high ph ON pc.date = ph.date
      JOIN metric_price_low pl ON pc.date = pl.date
      ORDER BY pc.date DESC
      LIMIT 1000
    `)

    const data = result.rows.map((row) => ({
      timestamp: new Date(row.timestamp).toISOString(),
      open: parseFloat(row.open),
      high: parseFloat(row.high),
      low: parseFloat(row.low),
      close: parseFloat(row.close),
    }))

    return NextResponse.json(data.reverse())
  } catch (error) {
    console.error("Error fetching price models:", error)
    return NextResponse.json(
      { error: "Failed to fetch price models" },
      { status: 500 }
    )
  }
}
