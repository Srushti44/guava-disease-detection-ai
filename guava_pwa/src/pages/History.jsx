// src/pages/History.jsx
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'
import { getFarmerHistory } from '../services/api'

const STATUS_COLORS = { CONFIDENT: 'var(--c-success)', WARNING: 'var(--c-warn)', RETAKE: 'var(--c-accent)', INVALID: 'var(--c-error)' }

export default function History() {
  const { farmer } = useFarmer()
  const navigate = useNavigate()
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [expanded, setExpanded] = useState(null)

  useEffect(() => {
    const load = async () => {
      try {
        const data = await getFarmerHistory(farmer.id, 20)
        setHistory(data.history || [])
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [farmer.id])

  return (
    <div className="page-enter">
      {/* Header */}
      <div style={{ background: 'var(--c-dark)', borderBottom: 'var(--border-thick)', borderColor: 'var(--c-mid)', padding: '2rem 0' }}>
        <div className="container">
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.2em', color: 'var(--c-accent)', marginBottom: '0.5rem' }}>Farm Records</div>
          <h2 style={{ color: 'var(--c-white)' }}>DIAGNOSIS<br /><span style={{ color: 'var(--c-accent)' }}>HISTORY</span></h2>
          <p style={{ color: 'var(--c-muted)', marginTop: '0.5rem', fontFamily: 'var(--font-ui)', fontSize: '0.75rem' }}>ID: {farmer.id} · {history.length} records</p>
        </div>
      </div>

      <div className="container" style={{ padding: '2rem 1.5rem' }}>
        {loading && (
          <div style={{ textAlign: 'center', padding: '4rem' }}>
            <div className="spinner" style={{ margin: '0 auto 1rem' }}></div>
            <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.7rem', color: 'var(--c-mid)' }}>Loading your records...</div>
          </div>
        )}

        {error && (
          <div style={{ background: 'var(--c-error)', color: 'var(--c-white)', padding: '1rem', border: 'var(--border)', fontFamily: 'var(--font-ui)', fontSize: '0.8rem' }}>
            ⚠ {error}
          </div>
        )}

        {!loading && !error && history.length === 0 && (
          <div style={{ border: 'var(--border)', padding: '4rem', textAlign: 'center' }}>
            <div style={{ fontFamily: 'var(--font-display)', fontSize: '1rem', color: 'var(--c-muted)', marginBottom: '1rem' }}>NO RECORDS YET</div>
            <p style={{ color: 'var(--c-mid)', marginBottom: '1.5rem' }}>Your diagnosis history will appear here after your first scan.</p>
            <button className="btn" onClick={() => navigate('/scan')}>→ Start First Scan</button>
          </div>
        )}

        {!loading && history.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {history.map((item, i) => (
              <div key={item.id} style={{ border: 'var(--border)', background: 'var(--c-white)', boxShadow: expanded === i ? 'var(--shadow)' : '3px 3px 0 var(--c-muted)', transition: 'box-shadow 0.15s' }}>
                {/* Row header */}
                <div
                  onClick={() => setExpanded(expanded === i ? null : i)}
                  style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1rem 1.5rem', cursor: 'pointer', gap: '1rem' }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flex: 1, minWidth: 0 }}>
                    <div style={{ width: '8px', height: '8px', background: STATUS_COLORS[item.status] || 'var(--c-muted)', flexShrink: 0 }}></div>
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontFamily: 'var(--font-display)', fontSize: '0.9rem', letterSpacing: '0.02em', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{item.disease}</div>
                      <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', color: 'var(--c-mid)', marginTop: '0.1rem' }}>{item.timestamp?.split('.')[0]?.replace('T', ' ') || item.timestamp}</div>
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '0.8rem', alignItems: 'center', flexShrink: 0 }}>
                    <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.75rem', color: STATUS_COLORS[item.status] || 'var(--c-mid)', fontWeight: 700 }}>
                      {(item.confidence * 100).toFixed(0)}%
                    </span>
                    <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', color: 'var(--c-muted)' }}>{item.location || '—'}</span>
                    <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.75rem', color: 'var(--c-mid)' }}>{expanded === i ? '▲' : '▼'}</span>
                  </div>
                </div>

                {/* Expanded detail */}
                {expanded === i && (
                  <div style={{ borderTop: 'var(--border)', padding: '1.2rem 1.5rem', background: 'var(--c-bg)' }}>
                    <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-mid)', marginBottom: '0.5rem' }}>Recommendation</div>
                    <p style={{ fontSize: '0.82rem', whiteSpace: 'pre-line', lineHeight: 1.7, marginBottom: '1rem' }}>{item.recommendation}</p>
                    <button className="btn btn-sm btn-accent" onClick={() => navigate('/chat', { state: { disease: item.disease, confidence: item.confidence } })}>
                      Ask Agent About This →
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
