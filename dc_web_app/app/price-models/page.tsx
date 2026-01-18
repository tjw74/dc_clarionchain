import { PriceModelsChart } from "@/components/price-models-chart"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

export default function PriceModelsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-4xl font-bold tracking-tight">Price Models</h1>
        <p className="text-muted-foreground mt-2">
          Bitcoin price models and historical data visualization
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Bitcoin Price History</CardTitle>
          <CardDescription>
            Open, High, Low, and Close prices over time
          </CardDescription>
        </CardHeader>
        <CardContent>
          <PriceModelsChart />
        </CardContent>
      </Card>
    </div>
  )
}
