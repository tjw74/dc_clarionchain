import { MVRVChart } from "@/components/mvrv-chart"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

export default function MVRVPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-4xl font-bold tracking-tight">MVRV Ratio</h1>
        <p className="text-muted-foreground mt-2">
          Market Value to Realized Value ratio analysis with Z-score calculations
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>MVRV Ratio</CardTitle>
          <CardDescription>
            Market Value divided by Realized Value over time
          </CardDescription>
        </CardHeader>
        <CardContent>
          <MVRVChart />
        </CardContent>
      </Card>
    </div>
  )
}
