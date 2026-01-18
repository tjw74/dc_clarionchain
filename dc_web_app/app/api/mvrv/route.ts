import { NextResponse } from "next/server"
import pool from "@/lib/db"

export async function GET() {
  try {
    const result = await pool.query(`
      SELECT 
        date::timestamp as timestamp,
        ratio as mvrv_ratio,
        CASE 
          WHEN stddev_2y > 0 THEN (ratio - mean_2y) / stddev_2y
          ELSE NULL
        END as zscore_2yr,
        CASE 
          WHEN stddev_4y > 0 THEN (ratio - mean_4y) / stddev_4y
          ELSE NULL
        END as zscore_4yr,
        CASE 
          WHEN stddev_full > 0 THEN (ratio - mean_full) / stddev_full
          ELSE NULL
        END as zscore_full
      FROM (
        SELECT 
          mc.date,
          CASE 
            WHEN rc.value > 0 THEN mc.value / rc.value 
            ELSE NULL 
          END as ratio,
          AVG(CASE WHEN rc.value > 0 THEN mc.value / rc.value ELSE NULL END) OVER (
            ORDER BY mc.date ASC 
            ROWS BETWEEN 729 PRECEDING AND CURRENT ROW
          ) as mean_2y,
          STDDEV(CASE WHEN rc.value > 0 THEN mc.value / rc.value ELSE NULL END) OVER (
            ORDER BY mc.date ASC 
            ROWS BETWEEN 729 PRECEDING AND CURRENT ROW
          ) as stddev_2y,
          AVG(CASE WHEN rc.value > 0 THEN mc.value / rc.value ELSE NULL END) OVER (
            ORDER BY mc.date ASC 
            ROWS BETWEEN 1459 PRECEDING AND CURRENT ROW
          ) as mean_4y,
          STDDEV(CASE WHEN rc.value > 0 THEN mc.value / rc.value ELSE NULL END) OVER (
            ORDER BY mc.date ASC 
            ROWS BETWEEN 1459 PRECEDING AND CURRENT ROW
          ) as stddev_4y,
          AVG(CASE WHEN rc.value > 0 THEN mc.value / rc.value ELSE NULL END) OVER (
            ORDER BY mc.date ASC 
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
          ) as mean_full,
          STDDEV(CASE WHEN rc.value > 0 THEN mc.value / rc.value ELSE NULL END) OVER (
            ORDER BY mc.date ASC 
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
          ) as stddev_full
        FROM metric_market_cap mc
        JOIN metric_realized_cap rc ON mc.date = rc.date
        ORDER BY mc.date ASC
      ) subquery
      WHERE ratio IS NOT NULL
      ORDER BY date DESC
      LIMIT 1000
    `)

    const data = result.rows.map((row) => ({
      timestamp: new Date(row.timestamp).toISOString(),
      mvrv_ratio: row.mvrv_ratio ? parseFloat(row.mvrv_ratio) : null,
      zscore_2yr: row.zscore_2yr ? parseFloat(row.zscore_2yr) : null,
      zscore_4yr: row.zscore_4yr ? parseFloat(row.zscore_4yr) : null,
      zscore_full: row.zscore_full ? parseFloat(row.zscore_full) : null,
    }))

    return NextResponse.json(data.reverse())
  } catch (error) {
    console.error("Error fetching MVRV data:", error)
    return NextResponse.json(
      { error: "Failed to fetch MVRV data" },
      { status: 500 }
    )
  }
}
