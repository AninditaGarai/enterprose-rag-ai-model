import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card'
import { Button } from '../components/ui/button'
import { Users, FileText, MessageSquare, ThumbsUp, Trash2 } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts'

interface UserStats {
  total_users: number
  active_users: number
  users_by_role: Record<string, number>
}

interface DocumentStats {
  total_documents: number
  documents_by_status: Record<string, number>
  total_chunks: number
}

interface SystemStats {
  user_stats: UserStats
  document_stats: DocumentStats
  total_evaluations: number
  total_feedback: number
}

interface User {
  id: string
  email: string
  full_name: string
  role: string
  is_active: boolean
  created_at: string
}

interface Document {
  id: number
  filename: string
  file_type: string
  status: string
  upload_time: string
  total_chunks: number
}

interface TokenUsageData {
  date: string
  tokens: number
}

interface PopularQuestionData {
  question: string
  count: number
}

interface FailedQueryData {
  question: string
  created_at: string
  latency_ms?: number
}

interface LatencyData {
  date: string
  avg_latency_ms: number
}

export default function Admin() {
  const [activeTab, setActiveTab] = useState<'stats' | 'users' | 'documents'>('stats')
  const queryClient = useQueryClient()

  const token = localStorage.getItem('token')

  const { data: stats } = useQuery({
    queryKey: ['admin-stats'],
    queryFn: async () => {
      const response = await fetch('http://localhost:8000/admin/stats', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to fetch stats')
      return response.json() as Promise<SystemStats>
    },
  })

  const { data: users } = useQuery({
    queryKey: ['admin-users'],
    queryFn: async () => {
      const response = await fetch('http://localhost:8000/admin/users', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to fetch users')
      return response.json() as Promise<User[]>
    },
    enabled: activeTab === 'users',
  })

  const { data: documents } = useQuery({
    queryKey: ['admin-documents'],
    queryFn: async () => {
      const response = await fetch('http://localhost:8000/admin/documents', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to fetch documents')
      return response.json() as Promise<Document[]>
    },
    enabled: activeTab === 'documents',
  })

  const { data: tokenUsage } = useQuery({
    queryKey: ['admin-token-usage'],
    queryFn: async () => {
      const response = await fetch('http://localhost:8000/admin/analytics/token-usage', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to fetch token usage')
      return response.json() as Promise<TokenUsageData[]>
    },
  })

  const { data: popularQuestions } = useQuery({
    queryKey: ['admin-popular-questions'],
    queryFn: async () => {
      const response = await fetch('http://localhost:8000/admin/analytics/popular-questions', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to fetch popular questions')
      return response.json() as Promise<PopularQuestionData[]>
    },
  })

  const { data: failedQueries } = useQuery({
    queryKey: ['admin-failed-queries'],
    queryFn: async () => {
      const response = await fetch('http://localhost:8000/admin/analytics/failed-queries', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to fetch failed queries')
      return response.json() as Promise<FailedQueryData[]>
    },
  })

  const { data: latency } = useQuery({
    queryKey: ['admin-latency'],
    queryFn: async () => {
      const response = await fetch('http://localhost:8000/admin/analytics/latency', {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to fetch latency')
      return response.json() as Promise<LatencyData[]>
    },
  })

  const deleteDocumentMutation = useMutation({
    mutationFn: async (docId: number) => {
      const response = await fetch(`http://localhost:8000/admin/documents/${docId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Failed to delete document')
      return response.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-documents'] })
      queryClient.invalidateQueries({ queryKey: ['admin-stats'] })
    },
  })

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">Admin Dashboard</h1>

      <div className="flex gap-2 mb-6">
        <Button
          variant={activeTab === 'stats' ? 'default' : 'outline'}
          onClick={() => setActiveTab('stats')}
        >
          Statistics
        </Button>
        <Button
          variant={activeTab === 'users' ? 'default' : 'outline'}
          onClick={() => setActiveTab('users')}
        >
          Users
        </Button>
        <Button
          variant={activeTab === 'documents' ? 'default' : 'outline'}
          onClick={() => setActiveTab('documents')}
        >
          Documents
        </Button>
      </div>

      {activeTab === 'stats' && stats && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Users</CardTitle>
                <Users className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stats.user_stats.total_users}</div>
                <p className="text-xs text-muted-foreground">
                  {stats.user_stats.active_users} active
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Documents</CardTitle>
                <FileText className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stats.document_stats.total_documents}</div>
                <p className="text-xs text-muted-foreground">
                  {stats.document_stats.total_chunks} chunks
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Evaluations</CardTitle>
                <MessageSquare className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stats.total_evaluations}</div>
                <p className="text-xs text-muted-foreground">Total runs</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Feedback</CardTitle>
                <ThumbsUp className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stats.total_feedback}</div>
                <p className="text-xs text-muted-foreground">Total submissions</p>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card>
              <CardHeader>
                <CardTitle>Users by Role</CardTitle>
              </CardHeader>
              <CardContent>
                {Object.entries(stats.user_stats.users_by_role).map(([role, count]) => (
                  <div key={role} className="flex justify-between py-2 border-b">
                    <span className="capitalize">{role}</span>
                    <span className="font-semibold">{count}</span>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Documents by Status</CardTitle>
              </CardHeader>
              <CardContent>
                {Object.entries(stats.document_stats.documents_by_status).map(([status, count]) => (
                  <div key={status} className="flex justify-between py-2 border-b">
                    <span className="capitalize">{status}</span>
                    <span className="font-semibold">{count}</span>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </>
      )}

      {activeTab === 'users' && (
        <Card>
          <CardHeader>
            <CardTitle>All Users</CardTitle>
            <CardDescription>Manage user accounts and roles</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-2">Name</th>
                    <th className="text-left py-2">Email</th>
                    <th className="text-left py-2">Role</th>
                    <th className="text-left py-2">Status</th>
                    <th className="text-left py-2">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {users?.map((user) => (
                    <tr key={user.id} className="border-b">
                      <td className="py-2">{user.full_name}</td>
                      <td className="py-2">{user.email}</td>
                      <td className="py-2 capitalize">{user.role}</td>
                      <td className="py-2">
                        <span
                          className={`px-2 py-1 rounded text-xs ${
                            user.is_active
                              ? 'bg-green-100 text-green-800'
                              : 'bg-red-100 text-red-800'
                          }`}
                        >
                          {user.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="py-2 text-sm text-muted-foreground">
                        {new Date(user.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === 'documents' && (
        <Card>
          <CardHeader>
            <CardTitle>All Documents</CardTitle>
            <CardDescription>Manage uploaded documents</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-2">Filename</th>
                    <th className="text-left py-2">Type</th>
                    <th className="text-left py-2">Status</th>
                    <th className="text-left py-2">Chunks</th>
                    <th className="text-left py-2">Uploaded</th>
                    <th className="text-left py-2">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {documents?.map((doc) => (
                    <tr key={doc.id} className="border-b">
                      <td className="py-2">{doc.filename}</td>
                      <td className="py-2 uppercase">{doc.file_type}</td>
                      <td className="py-2">
                        <span
                          className={`px-2 py-1 rounded text-xs ${
                            doc.status === 'ready'
                              ? 'bg-green-100 text-green-800'
                              : doc.status === 'processing'
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-red-100 text-red-800'
                          }`}
                        >
                          {doc.status}
                        </span>
                      </td>
                      <td className="py-2">{doc.total_chunks}</td>
                      <td className="py-2 text-sm text-muted-foreground">
                        {new Date(doc.upload_time).toLocaleDateString()}
                      </td>
                      <td className="py-2">
                        <Button
                          variant="destructive"
                          size="sm"
                          onClick={() => deleteDocumentMutation.mutate(doc.id)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Analytics Section */}
      <div className="mt-8 space-y-8">
        <h2 className="text-2xl font-bold">Analytics</h2>

        {/* Token Usage Chart */}
        <Card>
          <CardHeader>
            <CardTitle>Daily Token Usage (Last 30 Days)</CardTitle>
          </CardHeader>
          <CardContent>
            {tokenUsage && tokenUsage.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={tokenUsage}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="tokens" stroke="#8884d8" name="Tokens" />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-muted-foreground text-center py-8">No data available</p>
            )}
          </CardContent>
        </Card>

        {/* Response Latency Chart */}
        <Card>
          <CardHeader>
            <CardTitle>Average Response Latency (Last 30 Days)</CardTitle>
          </CardHeader>
          <CardContent>
            {latency && latency.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={latency}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="avg_latency_ms" stroke="#82ca9d" name="Avg Latency (ms)" />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-muted-foreground text-center py-8">No data available</p>
            )}
          </CardContent>
        </Card>

        {/* Popular Questions Chart */}
        <Card>
          <CardHeader>
            <CardTitle>Top 10 Most Asked Questions</CardTitle>
          </CardHeader>
          <CardContent>
            {popularQuestions && popularQuestions.length > 0 ? (
              <ResponsiveContainer width="100%" height={400}>
                <BarChart data={popularQuestions}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="question" tickFormatter={(value) => value.length > 30 ? value.substring(0, 30) + '...' : value} />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="count" fill="#8884d8" name="Count" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-muted-foreground text-center py-8">No data available</p>
            )}
          </CardContent>
        </Card>

        {/* Failed Queries Table */}
        <Card>
          <CardHeader>
            <CardTitle>Recent Failed Queries</CardTitle>
            <CardDescription>Queries where context was insufficient</CardDescription>
          </CardHeader>
          <CardContent>
            {failedQueries && failedQueries.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-2">Question</th>
                      <th className="text-left py-2">Time</th>
                      <th className="text-left py-2">Latency (ms)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {failedQueries.map((query, idx) => (
                      <tr key={idx} className="border-b">
                        <td className="py-2 max-w-md truncate">{query.question}</td>
                        <td className="py-2 text-sm text-muted-foreground">
                          {new Date(query.created_at).toLocaleString()}
                        </td>
                        <td className="py-2">{query.latency_ms || 'N/A'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-muted-foreground text-center py-8">No data available</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
