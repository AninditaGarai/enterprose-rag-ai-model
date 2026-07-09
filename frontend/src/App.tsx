import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import Upload from './pages/Upload'
import Chat from './pages/Chat'
import Evaluation from './pages/Evaluation'
import Login from './pages/Login'
import Register from './pages/Register'
import Admin from './pages/Admin'

function AppContent() {
  const { user, logout } = useAuth()

  const isAdmin = user?.role === 'admin'

  return (
    <div className="min-h-screen bg-background">
      <nav className="border-b">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold">Enterprise RAG Platform</h1>
            <div className="flex gap-4 items-center">
              {user ? (
                <>
                  <Link to="/upload" className="text-foreground hover:text-primary">
                    Upload
                  </Link>
                  <Link to="/chat" className="text-foreground hover:text-primary">
                    Chat
                  </Link>
                  <Link to="/evaluation" className="text-foreground hover:text-primary">
                    Evaluation
                  </Link>
                  {isAdmin && (
                    <Link to="/admin" className="text-foreground hover:text-primary">
                      Admin
                    </Link>
                  )}
                  <span className="text-sm text-muted-foreground">{user.full_name}</span>
                  <button onClick={logout} className="text-foreground hover:text-primary">
                    Logout
                  </button>
                </>
              ) : (
                <>
                  <Link to="/login" className="text-foreground hover:text-primary">
                    Login
                  </Link>
                  <Link to="/register" className="text-foreground hover:text-primary">
                    Register
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      </nav>
      <main>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/" element={
            <ProtectedRoute>
              <Upload />
            </ProtectedRoute>
          } />
          <Route path="/upload" element={
            <ProtectedRoute>
              <Upload />
            </ProtectedRoute>
          } />
          <Route path="/chat" element={
            <ProtectedRoute>
              <Chat />
            </ProtectedRoute>
          } />
          <Route path="/evaluation" element={
            <ProtectedRoute>
              <Evaluation />
            </ProtectedRoute>
          } />
          <Route path="/admin" element={
            <ProtectedRoute>
              {isAdmin ? <Admin /> : <div>Access Denied</div>}
            </ProtectedRoute>
          } />
        </Routes>
      </main>
    </div>
  )
}

function App() {
  return (
    <Router>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </Router>
  )
}

export default App
