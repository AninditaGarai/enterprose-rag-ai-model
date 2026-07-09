import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message)
    return Promise.reject(error)
  }
)

export const api = {
  // Documents
  uploadDocument: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    
    const response = await axios.post(`${API_BASE_URL}/documents/upload`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    
    return response.data
  },
  
  ingestUrl: async (url: string, filename: string) => {
    const response = await apiClient.post('/documents/url', { url, filename })
    return response.data
  },
  
  listDocuments: async () => {
    const response = await apiClient.get('/documents')
    return response.data
  },
  
  deleteDocument: async (id: number) => {
    const response = await apiClient.delete(`/documents/${id}`)
    return response.data
  },
  
  // Query
  query: async (query: string, sessionId?: string, documentIds?: number[]) => {
    const response = await apiClient.post('/query', {
      query,
      session_id: sessionId,
      document_ids: documentIds,
    })
    return response.data
  },
  
  compareDocuments: async (query: string, documentIds: number[]) => {
    const response = await apiClient.post('/query/compare', {
      query,
      document_ids: documentIds,
    })
    return response.data
  },
  
  // Conversations
  getConversation: async (sessionId: string) => {
    const response = await apiClient.get(`/conversations/${sessionId}`)
    return response.data
  },
  
  deleteConversation: async (sessionId: string) => {
    const response = await apiClient.delete(`/conversations/${sessionId}`)
    return response.data
  },
  
  // Evaluation
  getMetrics: async () => {
    const response = await apiClient.get('/evaluation/metrics')
    return response.data
  },
  
  runEvaluation: async (query: string, answer: string, chunkIds: number[]) => {
    const response = await apiClient.post('/evaluation/run', {
      query,
      answer,
      chunk_ids: chunkIds,
    })
    return response.data
  },
  
  getHistory: async () => {
    const response = await apiClient.get('/evaluation/history')
    return response.data
  },
}
