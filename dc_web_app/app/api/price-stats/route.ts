import { NextResponse } from "next/server"
import pool from "@/lib/db"

export async function GET() {
  try {
    // Get latest price from exchange_prices (most recent)
    const latestPriceResult = await pool.query(`
      SELECT 
        price,
        timestamp,
        exchange
      FROM exchange_prices
      WHERE exchange = 'coinbase'
      ORDER BY timestamp DESC
      LIMIT 1
    `)

    // Get price from 24 hours ago for change calculation
    const price24hAgoResult = await pool.query(`
      SELECT 
        price
      FROM exchange_prices
      WHERE exchange = 'coinbase'
        AND timestamp <= NOW() - INTERVAL '24 hours'
      ORDER BY timestamp DESC
      LIMIT 1
    `)

    // Get latest price from metric_price_close (BitView data, more accurate for historical)
    const latestCloseResult = await pool.query(`
      SELECT 
        value as price,
        date
      FROM metric_price_close
      ORDER BY date DESC
      LIMIT 1
    `)

    let currentPrice = null
    let price24hAgo = null
    let priceChange24h = null
    let priceChangePercent24h = null

    // Use exchange_prices if available, otherwise use metric_price_close
    if (latestPriceResult.rows.length > 0) {
      currentPrice = parseFloat(latestPriceResult.rows[0].price)
    } else if (latestCloseResult.rows.length > 0) {
      currentPrice = parseFloat(latestCloseResult.rows[0].price)
    }

    if (price24hAgoResult.rows.length > 0) {
      price24hAgo = parseFloat(price24hAgoResult.rows[0].price)
    } else {
      // Fallback: get price from 24 hours ago from metric_price_close
      const price24hCloseResult = await pool.query(`
        SELECT 
          value as price
        FROM metric_price_close
        WHERE date <= CURRENT_DATE - INTERVAL '1 day'
        ORDER BY date DESC
        LIMIT 1
      `)
      if (price24hCloseResult.rows.length > 0) {
        price24hAgo = parseFloat(price24hCloseResult.rows[0].price)
      }
    }

    if (currentPrice && price24hAgo) {
      priceChange24h = currentPrice - price24hAgo
      priceChangePercent24h = ((priceChange24h / price24hAgo) * 100)
    }

    return NextResponse.json({
      currentPrice,
      priceChange24h,
      priceChangePercent24h,
      timestamp: latestPriceResult.rows[0]?.timestamp || latestCloseResult.rows[0]?.date
    })
  } catch (error) {
    console.error("Error fetching price stats:", error)
    return NextResponse.json(
      { error: "Failed to fetch price stats" },
      { status: 500 }
    )
  }
}
