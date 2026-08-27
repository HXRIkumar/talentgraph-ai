import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/authStore.js'
import Layout from './components/Layout/Layout.jsx'
import { RouteErrorBoundary } from './components/ErrorBoundary.jsx'
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'
import TalentGraph from './pages/TalentGraph.jsx'
import CareerTrajectory from './pages/CareerTrajectory.jsx'
import WorkforceDashboard from './pages/WorkforceDashboard.jsx'
import AILab from './pages/AILab.jsx'
import Analysis from './pages/Analysis.jsx'
import AdminDashboard from './pages/AdminDashboard.jsx'

const ProtectedRoute = ({ children }) => {
    const { isAuthenticated } = useAuthStore()
    if (!isAuthenticated) return <Navigate to="/login" replace />
    // Boundary sits inside Layout so a page that throws keeps the nav usable.
    return <Layout><RouteErrorBoundary>{children}</RouteErrorBoundary></Layout>
}

const AdminRoute = ({ children }) => {
    const { isAuthenticated, user } = useAuthStore()
    if (!isAuthenticated) return <Navigate to="/login" replace />
    if (user?.role !== 'admin') return <Navigate to="/dashboard" replace />
    return <Layout><RouteErrorBoundary>{children}</RouteErrorBoundary></Layout>
}

function App() {
    return (
        <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/talent-graph" element={<ProtectedRoute><TalentGraph /></ProtectedRoute>} />
            <Route path="/career" element={<ProtectedRoute><CareerTrajectory /></ProtectedRoute>} />
            <Route path="/workforce" element={<ProtectedRoute><WorkforceDashboard /></ProtectedRoute>} />
            <Route path="/lab" element={<ProtectedRoute><AILab /></ProtectedRoute>} />
            <Route path="/analysis/:id" element={<ProtectedRoute><Analysis /></ProtectedRoute>} />
            <Route path="/admin" element={<AdminRoute><AdminDashboard /></AdminRoute>} />
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
    )
}

export default App
