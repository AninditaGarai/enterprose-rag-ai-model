import { useState } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { api } from "../api/client"
import { Button } from "../components/ui/button"
import { Input } from "../components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card"
import { Upload as UploadIcon, FileText, Trash2, CheckCircle, Clock, XCircle } from "lucide-react"

interface Document {
  id: number
  filename: string
  file_type: string
  status: string
  upload_time: string
  total_chunks: number
}

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null)
  const [url, setUrl] = useState("")
  const [filename, setFilename] = useState("")
  const queryClient = useQueryClient()

  const { data: documents, isLoading } = useQuery({
    queryKey: ["documents"],
    queryFn: api.listDocuments,
    refetchInterval: (data) => {
      if (!Array.isArray(data)) return false
      const hasProcessing = data.some((doc: Document) => doc.status === "processing")
      return hasProcessing ? 3000 : false
    },
  })

  const uploadMutation = useMutation({
    mutationFn: api.uploadDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
      setFile(null)
    },
  })

  const urlMutation = useMutation({
    mutationFn: () => api.ingestUrl(url, filename),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
      setUrl("")
      setFilename("")
    },
  })

  const deleteMutation = useMutation({
    mutationFn: api.deleteDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
    },
  })

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "ready": return <CheckCircle className="h-5 w-5 text-green-500" />
      case "processing": return <Clock className="h-5 w-5 text-yellow-500" />
      case "failed": return <XCircle className="h-5 w-5 text-red-500" />
      default: return null
    }
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-4xl mx-auto space-y-8">
        <h1 className="text-3xl font-bold mb-2">Upload Documents</h1>
        <Card>
          <CardHeader>
            <CardTitle>Upload File</CardTitle>
            <CardDescription>Supported formats: PDF, DOCX, TXT</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex gap-4">
              <Input type="file" accept=".pdf,.docx,.txt" onChange={(e) => setFile(e.target.files?.[0] || null)} className="cursor-pointer flex-1" />
              <Button onClick={() => file && uploadMutation.mutate(file)} disabled={!file || uploadMutation.isPending}>
                <UploadIcon className="h-4 w-4 mr-2" />Upload
              </Button>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Ingest from URL</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <Input placeholder="https://example.com" value={url} onChange={(e) => setUrl(e.target.value)} />
              <Input placeholder="Document name" value={filename} onChange={(e) => setFilename(e.target.value)} />
              <Button onClick={() => url && filename && urlMutation.mutate()} disabled={!url || !filename || urlMutation.isPending}>
                <UploadIcon className="h-4 w-4 mr-2" />Ingest URL
              </Button>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Documents</CardTitle></CardHeader>
          <CardContent>
            {isLoading ? <p>Loading...</p> : documents?.length > 0 ? (
              <div className="space-y-2">
                {documents.map((doc: Document) => (
                  <div key={doc.id} className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center gap-4">
                      <FileText className="h-5 w-5" />
                      <div>
                        <p className="font-medium">{doc.filename}</p>
                        <p className="text-sm text-muted-foreground">{doc.file_type.toUpperCase()} • {doc.total_chunks} chunks</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      {getStatusIcon(doc.status)}
                      <Button variant="ghost" size="icon" onClick={() => deleteMutation.mutate(doc.id)}>
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            ) : <p className="text-muted-foreground">No documents uploaded yet.</p>}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
