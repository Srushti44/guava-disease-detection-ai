// src/components/Navbar.jsx
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'

export default function Navbar() {
  const { farmer, logout } = useFarmer()
  const location = useLocation()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const isActive = (path) => location.pathname === path ? 'nav-link active' : 'nav-link'

  if (!farmer) return null

  return (
    <nav className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="navbar-logo">
          GUAVA<span>MD</span>
        </Link>
        <div className="navbar-links">
          <Link to="/" className={isActive('/')}>Home</Link>
          <Link to="/scan" className={isActive('/scan')}>Scan</Link>
          <Link to="/chat" className={isActive('/chat')}>Agent</Link>
          <Link to="/history" className={isActive('/history')}>History</Link>
          <Link to="/profile" className={isActive('/profile')}>Profile</Link>
          <button className="btn btn-sm btn-outline" style={{ color: 'var(--c-muted)', borderColor: 'var(--c-muted)', marginLeft: '0.5rem' }} onClick={handleLogout}>
            Exit
          </button>
        </div>
      </div>
    </nav>
  )
}
