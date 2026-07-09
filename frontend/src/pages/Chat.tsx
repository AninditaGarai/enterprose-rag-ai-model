import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../api/client'
import { Button } from '../components/ui/button'
import { Input } from '../components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card'
import { Switch } from '../components/ui/switch'
import { Label } from '../components/ui/label'
import { Send, FileText, CheckCircle, ChevronDown, ChevronUp, ThumbsUp, ThumbsDown } from 'lucide-react'

interface Document {
  id: number
  filename: string
  file_type: string
  status: string
  upload_time: string
  total_chunks: number
}

interface Message {
  role: 'user' | 'assistant'
  content: string
  citations?: Array<{
    id: number
    doc: string
    page: number
    snippet: string
  }>
  feedbackSubmitted?: boolean
}

export default function Chat() {
  const [query, setQuery] = useState('')
  const [sessionId, setSessionId] = useState(() => {
    return `session-${Date.now()}`
  })
  const [selectedDocs, setSelectedDocs] = useState<number[]>([])
  const [compareMode, setCompareMode] = useState(false)
  const [expandedCitations, setExpandedCitations] = useState<number | null>(null)
  const [feedbackSubmitted, setFeedbackSubmitted] = useState<Set<number>>(new Set())
  const queryClient = useQueryClient()

  const { data: documents } = useQuery({
    queryKey: ['documents'],
    queryFn: api.listDocuments,
  })

  const { data: conversation } = useQuery({
    queryKey: ['conversation', sessionId],
    queryFn: () => api.getConversation(sessionId),
  })

  const queryMutation = useMutation({
    mutationFn: async (queryText: string) => {
      if (compareMode && selectedDocs.length > 1) {
        return api.compareDocuments(queryText, selectedDocs)
      } else {
        return api.query(queryText, sessionId, selectedDocs.length > 0 ? selectedDocs : undefined)
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversation', sessionId] })
    },
  })

  const handleSend = () => {
    if (query.trim()) {
      queryMutation.mutate(query)
      setQuery('')
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const toggleDocSelection = (docId: number) => {
    setSelectedDocs(prev =>
      prev.includes(docId) ? prev.filter(id => id !== docId) : [...prev, docId]
    )
  }

  const submitFeedback = async (messageIndex: number, rating: number, question: string, answer: string) => {
    try {
      const token = localStorage.getItem('token')
      await fetch('http://localhost:8000/feedback/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          session_id: sessionId,
          question,
          answer,
          rating,
        }),
      })
      setFeedbackSubmitted(prev => new Set([...prev, messageIndex]))
    } catch (error) {
      console.error('Failed to submit feedback:', error)
    }
  }

  const readyDocuments = documents?.filter((doc: Document) => doc.status === 'ready') || []

  return (
    <div className="container mx-auto px-4 py-8 h-screen flex flex-col">
      <div className="flex-1 flex gap-6 overflow-hidden">
        {/* Sidebar - Document Selection */}
        <Card className="w-64 flex-shrink-0">
          <CardHeader>
            <CardTitle className="text-lg">Documents</CardTitle>
            <CardDescription>Select documents to search</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 overflow-y-auto max-h-[calc(100vh-200px)]">
            {readyDocuments.length === 0 ? (
              <p className="text-sm text-muted-foreground">No ready documents</p>
            ) : (
              readyDocuments.map((doc: Document) => (
                <div
                  key={doc.id}
                  className="flex items-center gap-2 p-2 hover:bg-accent rounded cursor-pointer"
                  onClick={() => toggleDocSelection(doc.id)}
                >
                  <CheckCircle
                    className={`h-4 w-4 ${
                      selectedDocs.includes(doc.id) ? 'text-primary' : 'text-muted-foreground'
                    }`}
                  />
                  <FileText className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm truncate">{doc.filename}</span>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Main Chat Area */}
        <div className="flex-1 flex flex-col gap-4">
          {/* Compare Mode Toggle */}
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center gap-4">
                <Switch
                  id="compare-mode"
                  checked={compareMode}
                  onCheckedChange={setCompareMode}
                  disabled={selectedDocs.length < 2}
                />
                <Label htmlFor="compare-mode">Compare documents</Label>
                {selectedDocs.length < 2 && compareMode && (
                  <span className="text-sm text-muted-foreground">
                    (Select at least 2 documents)
                  </span>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Messages */}
          <Card className="flex-1 overflow-hidden">
            <CardContent className="h-full overflow-y-auto p-6 space-y-4">
              {conversation?.messages && conversation.messages.length > 0 ? (
                conversation.messages.map((msg: Message, idx: number) => (
                  <div
                    key={idx}
                    className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-[80%] p-4 rounded-lg ${
                        msg.role === 'user'
                          ? 'bg-primary text-primary-foreground'
                          : 'bg-muted'
                      }`}
                    >
                      {msg.role === 'assistant' && msg.citations && msg.citations.length > 0 && (
                        <div className="mb-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() =>
                              setExpandedCitations(
                                expandedCitations === idx ? null : idx
                              )
                            }
                          >
                            {expandedCitations === idx ? (
                              <ChevronUp className="h-4 w-4 mr-2" />
                            ) : (
                              <ChevronDown className="h-4 w-4 mr-2" />
                            )}
                            Sources ({msg.citations.length})
                          </Button>
                          {expandedCitations === idx && (
                            <div className="mt-2 space-y-2">
                              {msg.citations.map((citation) => (
                                <Card key={citation.id} className="p-3">
                                  <p className="text-sm font-medium">{citation.doc}</p>
                                  <p className="text-xs text-muted-foreground">
                                    Page {citation.page}
                                  </p>
                                  <p className="text-sm mt-1">{citation.snippet}</p>
                                </Card>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                      {msg.role === 'assistant' && !feedbackSubmitted.has(idx) && (
                        <div className="mt-3 flex gap-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              const userMsg = conversation.messages[idx - 1]
                              submitFeedback(idx, 1, userMsg?.content || '', msg.content)
                            }}
                          >
                            <ThumbsUp className="h-4 w-4 mr-1" />
                            Helpful
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              const userMsg = conversation.messages[idx - 1]
                              submitFeedback(idx, -1, userMsg?.content || '', msg.content)
                            }}
                          >
                            <ThumbsDown className="h-4 w-4 mr-1" />
                            Not helpful
                          </Button>
                        </div>
                      )}
                      {msg.role === 'assistant' && feedbackSubmitted.has(idx) && (
                        <p className="mt-2 text-sm text-muted-foreground">Thanks for your feedback!</p>
                      )}
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-muted-foreground text-center">
                  Start a conversation by asking a question.
                </p>
              )}
            </CardContent>
          </Card>

          {/* Input */}
          <Card>
            <CardContent className="pt-6">
              <div className="flex gap-2">
                <Input
                  placeholder="Ask a question..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyPress={handleKeyPress}
                  disabled={queryMutation.isPending}
                />
                <Button
                  onClick={handleSend}
                  disabled={!query.trim() || queryMutation.isPending}
                >
                  <Send className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
