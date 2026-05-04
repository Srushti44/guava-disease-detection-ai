// src/components/BottomNav.jsx
import { useNavigate, useLocation } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'

const NAV = [
  { path: '/',        label: 'Home',    icon: HomeIcon },
  { path: '/scan',    label: 'Scan',    icon: ScanIcon },
  { path: '/chat',    label: 'Agent',   icon: ChatIcon },
  { path: '/history', label: 'History', icon: HistoryIcon },
  { path: '/profile', label: 'Profile', icon: ProfileIcon },
]

export default function BottomNav() {
  const { farmer } = useFarmer()
  const location = useLocation()
  const navigate = useNavigate()

  if (!farmer) return null

  return (
    <nav className="bottom-nav">
      {NAV.map(({ path, label, icon: Icon }) => (
        <button
          key={path}
          className={`bottom-nav-item ${location.pathname === path ? 'active' : ''}`}
          onClick={() => navigate(path)}
        >
          <Icon />
          {label}
        </button>
      ))}
    </nav>
  )
}

function HomeIcon() {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
    <path d="M3 9l9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z"/>
    <polyline points="9,22 9,12 15,12 15,22"/>
  </svg>
}
function ScanIcon() {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
    <rect x="3" y="3" width="18" height="18" rx="0"/>
    <circle cx="12" cy="12" r="3"/>
    <line x1="3" y1="12" x2="7" y2="12"/>
    <line x1="17" y1="12" x2="21" y2="12"/>
  </svg>
}
function ChatIcon() {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
    <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
  </svg>
}
function HistoryIcon() {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
    <polyline points="12,8 12,12 14,14"/>
    <path d="M3.05 11a9 9 0 1 0 .5-4H1"/>
    <polyline points="1,3 1,7 5,7"/>
  </svg>
}
function ProfileIcon() {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
    <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/>
    <circle cx="12" cy="7" r="4"/>
  </svg>
}
