import { NextResponse } from "next/server"
import pool from "@/lib/db"

export async function GET() {
  try {
    const result = await pool.query(`
      SELECT
        pc.date::timestamp as timestamp,
        pc.value as close,
        rp.value as realized_price,
        tmm.value as true_market_mean,
        vp.value as vaulted_price
      FROM metric_price_close pc
      LEFT JOIN metric_realized_price rp ON pc.date = rp.date
      LEFT JOIN metric_true_market_mean tmm ON pc.date = tmm.date
      LEFT JOIN metric_vaulted_price vp ON pc.date = vp.date
      ORDER BY pc.date DESC
      LIMIT 1000
    `)

    const data = result.rows.map((row) => ({
      timestamp: new Date(row.timestamp).toISOString(),
      close: row.close ? parseFloat(row.close) : null,
      realized_price: row.realized_price ? parseFloat(row.realized_price) : null,
      true_market_mean: row.true_market_mean ? parseFloat(row.true_market_mean) : null,
      vaulted_price: row.vaulted_price ? parseFloat(row.vaulted_price) : null,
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
