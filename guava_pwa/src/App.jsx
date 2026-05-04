// src/App.jsx
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { FarmerProvider, useFarmer } from './hooks/useFarmer'
import Navbar from './components/Navbar'
import BottomNav from './components/BottomNav'
import Login from './pages/Login'
import AccountSetup from './pages/AccountSetup'
import Home from './pages/Home'
import Scan from './pages/Scan'
import Chat from './pages/Chat'
import History from './pages/History'
import Profile from './pages/Profile'

function ProtectedRoute({ children }) {
  const { farmer } = useFarmer()
  if (!farmer) return <Navigate to="/login" replace />
  if (!farmer.setupDone) return <Navigate to="/setup" replace />
  return children
}

function AppRoutes() {
  const { farmer } = useFarmer()

  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/login" element={farmer ? <Navigate to="/" replace /> : <Login />} />
        <Route path="/setup" element={farmer && !farmer.setupDone ? <AccountSetup /> : <Navigate to="/" replace />} />
        <Route path="/" element={<ProtectedRoute><Home /></ProtectedRoute>} />
        <Route path="/scan" element={<ProtectedRoute><Scan /></ProtectedRoute>} />
        <Route path="/chat" element={<ProtectedRoute><Chat /></ProtectedRoute>} />
        <Route path="/history" element={<ProtectedRoute><History /></ProtectedRoute>} />
        <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <BottomNav />
    </>
  )
}

export default function App() {
  return (
    <FarmerProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </FarmerProvider>
  )
}
