// src/pages/Login.jsx
// Google Auth (Firebase) + Manual Farmer ID login
// To enable Google Auth: add your Firebase config to src/services/firebase.js

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'
import { healthCheck, googleAuth } from '../services/api'
import { signInWithGoogle, isFirebaseConfigured } from '../services/firebase'

export default function Login() {
  const [mode, setMode]       = useState('manual') // 'manual' | 'google'
  const [farmerId, setFarmerId] = useState('')
  const [name, setName]       = useState('')
  const [loading, setLoading] = useState(false)
  const [googleLoading, setGoogleLoading] = useState(false)
  const [error, setError]     = useState('')
  const { setFarmer }         = useFarmer()
  const navigate              = useNavigate()

  // ── Manual login ────────────────────────────────────────────────────────────
  const handleManualLogin = async (e) => {
    e.preventDefault()
    if (!farmerId.trim() || !name.trim()) { setError('Both fields are required.'); return }
    setLoading(true); setError('')
    try {
      await healthCheck()
      setFarmer({
        id: farmerId.trim().toUpperCase(),
        name: name.trim(),
        language: 'en',
        district: '',
        setupDone: false,
        authProvider: 'manual',
      })
      navigate('/setup')
    } catch {
      setError('Cannot connect to GuavaMD server. Make sure python run.py is running.')
    } finally { setLoading(false) }
  }

  // ── Google Sign-In ──────────────────────────────────────────────────────────
  const handleGoogleLogin = async () => {
    if (!isFirebaseConfigured()) {
      setError('Firebase not configured yet. Add your Firebase config to src/services/firebase.js and .env file.')
      return
    }
    setGoogleLoading(true); setError('')
    try {
      const { idToken, displayName } = await signInWithGoogle()
      const result = await googleAuth(idToken, displayName)

      setFarmer({
        id:           result.farmer_id,
        name:         result.name,
        email:        result.email,
        language:     'en',
        district:     '',
        setupDone:    !result.is_new,  // skip setup if returning farmer
        authProvider: 'google',
      })
      navigate(result.is_new ? '/setup' : '/')
    } catch (err) {
      setError(err.message || 'Google sign-in failed. Check Firebase config.')
    } finally { setGoogleLoading(false) }
  }

  return (
    <div style={{
      minHeight: '100vh',
      background: 'var(--c-dark)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: '2rem',
    }}>
      <div style={{ width: '100%', maxWidth: '500px' }}>

        {/* Logo */}
        <div style={{ marginBottom: '2.5rem' }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: 'clamp(2.2rem, 8vw, 3.5rem)', color: 'var(--c-white)', lineHeight: 1 }}>
            GUAVA<span style={{ color: 'var(--c-accent)' }}>MD</span>
          </div>
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.2em', color: 'var(--c-muted)', marginTop: '0.4rem' }}>
            AI Disease Detection · 6 Languages · Free
          </div>
          <div style={{ borderTop: '3px solid var(--c-mid)', marginTop: '1rem', paddingTop: '1rem' }}>
            <p style={{ color: 'var(--c-muted)', fontSize: '0.82rem' }}>
              Detect guava diseases instantly. Get treatment advice in your language.
            </p>
          </div>
        </div>

        {/* Tab switcher */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', marginBottom: '0', border: '3px solid var(--c-mid)' }}>
          {[['manual', 'Farmer ID'], ['google', 'Google']].map(([m, label]) => (
            <button key={m} onClick={() => { setMode(m); setError('') }} style={{
              padding: '0.8rem',
              background: mode === m ? 'var(--c-mid)' : 'transparent',
              color: mode === m ? 'var(--c-white)' : 'var(--c-muted)',
              border: 'none', cursor: 'pointer',
              fontFamily: 'var(--font-display)', fontSize: '0.7rem', letterSpacing: '0.05em',
              transition: 'all 0.15s',
            }}>
              {m === 'google' ? '🔵 ' : '👤 '}{label}
            </button>
          ))}
        </div>

        {/* Form card */}
        <div style={{
          border: '3px solid var(--c-mid)', borderTop: 'none',
          background: 'var(--c-bg)', padding: '2rem',
          boxShadow: '8px 8px 0 var(--c-mid)',
        }}>

          {/* ── Manual ── */}
          {mode === 'manual' && (
            <form onSubmit={handleManualLogin}>
              <Label>Your Name</Label>
              <input className="input" style={{ marginBottom: '1rem' }}
                placeholder="e.g. Ramesh Kumar"
                value={name} onChange={e => setName(e.target.value)} required />

              <Label>Farmer ID (create your own)</Label>
              <input className="input" style={{ marginBottom: '0.3rem' }}
                placeholder="e.g. FARMER_001 or RAMESH_UP"
                value={farmerId} onChange={e => setFarmerId(e.target.value)} required />
              <p style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', color: 'var(--c-mid)', marginBottom: '1.5rem' }}>
                Use the same ID every time — it links your history.
              </p>

              {error && <ErrorBox msg={error} />}

              <button type="submit" className="btn btn-full btn-lg" disabled={loading}>
                {loading
                  ? <><Spinner /> Connecting...</>
                  : 'Enter System →'}
              </button>
            </form>
          )}

          {/* ── Google ── */}
          {mode === 'google' && (
            <div>
              <p style={{ fontSize: '0.85rem', color: 'var(--c-mid)', marginBottom: '1.5rem', lineHeight: 1.6 }}>
                Sign in with your Google account. Your name and Farmer ID will be created automatically.
              </p>

              {!isFirebaseConfigured() && (
                <div style={{ background: 'var(--c-warn)', color: 'var(--c-white)', padding: '0.8rem', border: '2px solid var(--c-dark)', fontSize: '0.75rem', fontFamily: 'var(--font-ui)', marginBottom: '1rem' }}>
                  ⚠ Firebase not configured. See README for setup steps.
                </div>
              )}

              {error && <ErrorBox msg={error} />}

              <button
                className="btn btn-full btn-lg"
                style={{ background: isFirebaseConfigured() ? '#4285F4' : 'var(--c-muted)', borderColor: 'var(--c-dark)', boxShadow: '6px 6px 0 var(--c-dark)' }}
                onClick={handleGoogleLogin}
                disabled={googleLoading}
              >
                {googleLoading
                  ? <><Spinner /> Signing in...</>
                  : <><GoogleIcon /> Sign in with Google</>}
              </button>

              <div style={{ marginTop: '1.5rem', padding: '1rem', border: '2px solid var(--c-muted)', background: 'var(--c-white)' }}>
                <p style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-mid)', marginBottom: '0.5rem' }}>
                  Firebase Setup Steps
                </p>
                <ol style={{ fontSize: '0.75rem', color: 'var(--c-dark)', lineHeight: 1.8, paddingLeft: '1.2rem' }}>
                  <li>Go to <strong>console.firebase.google.com</strong></li>
                  <li>Create project → Authentication → Enable Google</li>
                  <li>Project Settings → Web App → copy config</li>
                  <li>Paste config into <code>src/services/firebase.js</code></li>
                  <li>Add <code>VITE_FIREBASE_*</code> keys to <code>.env</code></li>
                </ol>
              </div>
            </div>
          )}
        </div>

        {/* Stats */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', borderTop: '3px solid var(--c-mid)', marginTop: '2rem' }}>
          {[['16', 'Diseases'], ['6', 'Languages'], ['97%', 'Accuracy']].map(([n, l]) => (
            <div key={l} style={{ padding: '1rem', textAlign: 'center', borderRight: '2px solid var(--c-mid)' }}>
              <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.5rem', color: 'var(--c-accent)' }}>{n}</div>
              <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-muted)' }}>{l}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

// Small helpers
function Label({ children }) {
  return <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.62rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.4rem' }}>{children}</label>
}
function ErrorBox({ msg }) {
  return <div style={{ background: 'var(--c-error)', color: 'var(--c-white)', padding: '0.75rem', border: '2px solid var(--c-dark)', marginBottom: '1rem', fontFamily: 'var(--font-ui)', fontSize: '0.72rem' }}>⚠ {msg}</div>
}
function Spinner() {
  return <span className="spinner" style={{ width: '1rem', height: '1rem', borderWidth: '2px' }}></span>
}
function GoogleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" style={{ marginRight: '0.5rem' }}>
      <path fill="#fff" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
      <path fill="#fff" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
      <path fill="#fff" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
      <path fill="#fff" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
    </svg>
  )
}
