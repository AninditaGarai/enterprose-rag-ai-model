import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

interface Metric {
  timestamp: string
  faithfulness: number
  context_precision: number
}

interface Evaluation {
  id: number
  query: string
  answer: string
  faithfulness: number
  context_precision: number
  timestamp: string
}

export default function Evaluation() {
  const { data: metricsData } = useQuery({
    queryKey: ['metrics'],
    queryFn: api.getMetrics,
  })

  const { data: historyData } = useQuery({
    queryKey: ['history'],
    queryFn: api.getHistory,
  })

  const metrics = metricsData?.metrics || []
  const history = historyData || []

  // Calculate aggregate stats
  const avgFaithfulness = metrics.length > 0
    ? metrics.reduce((sum: number, m: Metric) => sum + m.faithfulness, 0) / metrics.length
    : 0

  const avgContextPrecision = metrics.length > 0
    ? metrics.reduce((sum: number, m: Metric) => sum + m.context_precision, 0) / metrics.length
    : 0

  const chartData = metrics.map((m: Metric) => ({
    time: new Date(m.timestamp).toLocaleDateString(),
    faithfulness: (m.faithfulness * 100).toFixed(1),
    contextPrecision: (m.context_precision * 100).toFixed(1),
  }))

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-6xl mx-auto space-y-8">
        <div>
          <h1 className="text-3xl font-bold mb-2">Evaluation Dashboard</h1>
          <p className="text-muted-foreground">
            Monitor RAG system performance metrics over time.
          </p>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card>
            <CardHeader>
              <CardTitle>Average Faithfulness</CardTitle>
              <CardDescription>Answer-groundedness in context</CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-4xl font-bold">{(avgFaithfulness * 100).toFixed(1)}%</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Average Context Precision</CardTitle>
              <CardDescription>Relevance of retrieved chunks</CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-4xl font-bold">{(avgContextPrecision * 100).toFixed(1)}%</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Total Queries</CardTitle>
              <CardDescription>Number of evaluated queries</CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-4xl font-bold">{metrics.length}</p>
            </CardContent>
          </Card>
        </div>

        {/* Chart */}
        <Card>
          <CardHeader>
            <CardTitle>Metrics Over Time</CardTitle>
            <CardDescription>Faithfulness and Context Precision trends</CardDescription>
          </CardHeader>
          <CardContent>
            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height={400}>
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="time" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="faithfulness"
                    stroke="#8884d8"
                    name="Faithfulness %"
                  />
                  <Line
                    type="monotone"
                    dataKey="contextPrecision"
                    stroke="#82ca9d"
                    name="Context Precision %"
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-muted-foreground text-center py-8">
                No metrics data available yet.
              </p>
            )}
          </CardContent>
        </Card>

        {/* History Table */}
        <Card>
          <CardHeader>
            <CardTitle>Evaluation History</CardTitle>
            <CardDescription>Recent query evaluations</CardDescription>
          </CardHeader>
          <CardContent>
            {history.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left p-2">Query</th>
                      <th className="text-left p-2">Answer Preview</th>
                      <th className="text-left p-2">Faithfulness</th>
                      <th className="text-left p-2">Context Precision</th>
                      <th className="text-left p-2">Timestamp</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((evaluation: Evaluation) => (
                      <tr key={evaluation.id} className="border-b">
                        <td className="p-2 max-w-xs truncate">{evaluation.query}</td>
                        <td className="p-2 max-w-xs truncate">{evaluation.answer}</td>
                        <td className="p-2">{(evaluation.faithfulness * 100).toFixed(1)}%</td>
                        <td className="p-2">{(evaluation.context_precision * 100).toFixed(1)}%</td>
                        <td className="p-2">{new Date(evaluation.timestamp).toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-muted-foreground text-center py-8">
                No evaluation history available yet.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
