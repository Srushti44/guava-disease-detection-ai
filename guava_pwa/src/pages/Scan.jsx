// src/pages/Scan.jsx — updated with ContextForm + SeverityMeter

import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'
import { predictDisease } from '../services/api'
import ContextForm from '../components/ContextForm'
import SeverityMeter from '../components/SeverityMeter'

const LANG_LABELS = { en: 'English', hi: 'हिन्दी', mr: 'मराठी', bn: 'বাংলা', ta: 'தமிழ்', ml: 'മലയാളം' }
const STATUS_COLOR = { CONFIDENT: 'var(--c-success)', WARNING: 'var(--c-warn)', RETAKE: 'var(--c-accent)', INVALID: 'var(--c-error)' }

export default function Scan() {
  const { farmer } = useFarmer()
  const navigate   = useNavigate()
  const fileRef    = useRef()
  const cameraRef  = useRef()

  const [preview,  setPreview]  = useState(null)
  const [file,     setFile]     = useState(null)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState('')
  const [result,   setResult]   = useState(null)
  const [language, setLanguage] = useState(farmer?.language || 'en')

  // Farmer context
  const [context, setContext] = useState({ durationDays: 0, affectedPart: '' })
  const handleContextChange = (field, value) => setContext(c => ({ ...c, [field]: value }))

  const handleFile = (f) => {
    if (!f) return
    const allowed = ['image/jpeg', 'image/png', 'image/jpg', 'image/webp']
    if (!allowed.includes(f.type)) { setError('Please upload a JPG or PNG image.'); return }
    if (f.size > 10 * 1024 * 1024) { setError('Image must be under 10MB.'); return }
    setError(''); setFile(f)
    setPreview(URL.createObjectURL(f))
    setResult(null)
  }

  const handlePredict = async () => {
    if (!file) { setError('Please select an image first.'); return }
    setLoading(true); setError('')
    try {
      const data = await predictDisease({
        file,
        farmerId:     farmer.id,
        district:     farmer.district || undefined,
        language,
        durationDays: context.durationDays,
        affectedPart: context.affectedPart || 'Unknown',
        runSeverity:  true,
      })
      setResult(data)
    } catch (err) {
      setError(err.message || 'Prediction failed. Please try again.')
    } finally { setLoading(false) }
  }

  return (
    <div className="page-enter">
      {/* Header */}
      <div style={{ background: 'var(--c-dark)', borderBottom: 'var(--border-thick)', borderColor: 'var(--c-mid)', padding: '2rem 0' }}>
        <div className="container">
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.62rem', textTransform: 'uppercase', letterSpacing: '0.2em', color: 'var(--c-accent)', marginBottom: '0.4rem' }}>
            Disease Detection
          </div>
          <h2 style={{ color: 'var(--c-white)' }}>SCAN YOUR<br /><span style={{ color: 'var(--c-accent)' }}>CROP</span></h2>
        </div>
      </div>

      <div className="container" style={{ padding: '2rem 1.5rem' }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>

          {/* ── LEFT: Upload + Context ── */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>

            {/* Language */}
            <div>
              <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.62rem', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.4rem' }}>
                Response Language
              </div>
              <div style={{ display: 'flex', gap: '0.3rem', flexWrap: 'wrap' }}>
                {Object.entries(LANG_LABELS).map(([code, label]) => (
                  <button key={code} onClick={() => setLanguage(code)} style={{
                    padding: '0.35rem 0.7rem',
                    border: language === code ? '2px solid var(--c-dark)' : '2px solid var(--c-muted)',
                    background: language === code ? 'var(--c-dark)' : 'transparent',
                    color: language === code ? 'var(--c-white)' : 'var(--c-mid)',
                    fontFamily: 'var(--font-body)', fontSize: '0.72rem', cursor: 'pointer',
                  }}>{label}</button>
                ))}
              </div>
            </div>

            {/* Context form */}
            <ContextForm values={context} onChange={handleContextChange} />

            {/* Drop zone */}
            <div
              onDrop={e => { e.preventDefault(); handleFile(e.dataTransfer.files[0]) }}
              onDragOver={e => e.preventDefault()}
              onClick={() => fileRef.current?.click()}
              style={{
                border: `3px dashed ${preview ? 'var(--c-mid)' : 'var(--c-muted)'}`,
                background: preview ? 'var(--c-white)' : 'var(--c-bg)',
                cursor: 'pointer', minHeight: '220px',
                display: 'flex', flexDirection: 'column',
                alignItems: 'center', justifyContent: 'center',
                padding: '1.5rem', overflow: 'hidden',
              }}
            >
              {preview
                ? <img src={preview} alt="Preview" style={{ maxHeight: '200px', maxWidth: '100%', objectFit: 'contain', border: 'var(--border)' }} />
                : <>
                    <div style={{ fontSize: '2.5rem', marginBottom: '0.8rem' }}>🌿</div>
                    <div style={{ fontFamily: 'var(--font-display)', fontSize: '0.75rem', letterSpacing: '0.05em', marginBottom: '0.3rem' }}>DROP IMAGE HERE</div>
                    <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', color: 'var(--c-mid)' }}>or click · JPG / PNG</div>
                  </>
              }
            </div>
            <input ref={fileRef}    type="file" accept="image/*"            style={{ display: 'none' }} onChange={e => handleFile(e.target.files[0])} />
            <input ref={cameraRef}  type="file" accept="image/*" capture="environment" style={{ display: 'none' }} onChange={e => handleFile(e.target.files[0])} />

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              <button className="btn btn-outline btn-sm" onClick={() => cameraRef.current?.click()}>📷 Camera</button>
              <button className="btn btn-outline btn-sm" onClick={() => fileRef.current?.click()}>📁 Gallery</button>
            </div>

            {error && (
              <div style={{ background: 'var(--c-error)', color: 'var(--c-white)', padding: '0.75rem', border: '2px solid var(--c-dark)', fontFamily: 'var(--font-ui)', fontSize: '0.72rem' }}>
                ⚠ {error}
              </div>
            )}

            <button
              className="btn btn-full btn-lg"
              style={{ background: loading ? 'var(--c-muted)' : 'var(--c-mid)' }}
              onClick={handlePredict}
              disabled={loading || !file}
            >
              {loading
                ? <><span className="spinner" style={{ width: '1rem', height: '1rem', borderWidth: '2px', borderColor: 'var(--c-white)', borderTopColor: 'transparent' }}></span> Analysing...</>
                : '→ Detect Disease'}
            </button>
          </div>

          {/* ── RIGHT: Result ── */}
          <div>
            {!result && !loading && (
              <div style={{ border: '3px dashed var(--c-muted)', padding: '3rem', textAlign: 'center', minHeight: '300px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
                <div style={{ fontFamily: 'var(--font-display)', fontSize: '0.75rem', color: 'var(--c-muted)', letterSpacing: '0.05em' }}>RESULT WILL APPEAR HERE</div>
                <p style={{ fontSize: '0.78rem', color: 'var(--c-muted)', marginTop: '0.6rem' }}>Upload a leaf or fruit image and click Detect.</p>
              </div>
            )}

            {loading && (
              <div style={{ border: 'var(--border)', background: 'var(--c-dark)', minHeight: '300px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '1rem', padding: '3rem' }}>
                <div className="spinner" style={{ width: '3rem', height: '3rem', borderColor: 'var(--c-mid)', borderTopColor: 'var(--c-accent)' }}></div>
                <div style={{ fontFamily: 'var(--font-display)', fontSize: '0.75rem', color: 'var(--c-white)', letterSpacing: '0.05em' }}>ANALYSING IMAGE...</div>
                <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.62rem', color: 'var(--c-muted)' }}>Running ensemble + severity analysis</div>
              </div>
            )}

            {result && !loading && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem' }}>
                {/* Status + disease */}
                <div style={{ border: 'var(--border)', background: 'var(--c-white)', boxShadow: 'var(--shadow)' }}>
                  <div style={{ background: STATUS_COLOR[result.status] || 'var(--c-mid)', padding: '0.7rem 1.2rem', display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ fontFamily: 'var(--font-display)', fontSize: '0.72rem', color: 'var(--c-white)', letterSpacing: '0.04em' }}>{result.status}</span>
                    <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.72rem', color: 'var(--c-white)' }}>{(result.confidence * 100).toFixed(1)}%</span>
                  </div>
                  <div style={{ padding: '1.2rem' }}>
                    <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-mid)', marginBottom: '0.2rem' }}>Detected Disease</div>
                    <h3 style={{ fontFamily: 'var(--font-display)', fontSize: '1.4rem', marginBottom: '0.3rem' }}>{result.disease}</h3>
                    {result.disease_en && result.disease_en !== result.disease && (
                      <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.68rem', color: 'var(--c-mid)' }}>{result.disease_en}</div>
                    )}
                    {/* Context chips */}
                    <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', marginTop: '0.8rem' }}>
                      {result.variety      && <Chip label="Variety"  value={result.variety} />}
                      {result.season       && <Chip label="Season"   value={result.season} />}
                      {result.affected_part && result.affected_part !== 'Unknown' && <Chip label="Part" value={result.affected_part} />}
                      {result.duration_days > 0 && <Chip label="Duration" value={`${result.duration_days}d`} />}
                    </div>
                  </div>
                </div>

                {/* Severity meter */}
                {result.severity && <SeverityMeter severity={result.severity} />}

                {/* Recommendation */}
                <div style={{ border: 'var(--border)', background: 'var(--c-bg)', padding: '1rem' }}>
                  <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-mid)', marginBottom: '0.5rem' }}>Treatment</div>
                  <p style={{ fontSize: '0.82rem', whiteSpace: 'pre-line', lineHeight: 1.7 }}>{result.recommendation}</p>
                </div>

                {/* Actions */}
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <button className="btn btn-sm btn-accent" onClick={() => navigate('/chat', {
                    state: {
                      disease:       result.disease_en || result.disease,
                      confidence:    result.confidence,
                      variety:       result.variety,
                      season:        result.season,
                      durationDays:  result.duration_days,
                      affectedPart:  result.affected_part,
                      district:      result.location_detected,
                      severityPct:   result.severity?.percentage || 0,
                      severityLevel: result.severity?.level_en || 'unknown',
                    }
                  })}>
                    Ask AI Agent →
                  </button>
                  <button className="btn btn-sm btn-outline" onClick={() => { setResult(null); setPreview(null); setFile(null); setContext({ durationDays: 0, affectedPart: '' }) }}>
                    New Scan
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <style>{`@media(max-width:768px){.scan-grid{grid-template-columns:1fr!important}}`}</style>
    </div>
  )
}

function Chip({ label, value }) {
  return (
    <div style={{ border: '1px solid var(--c-muted)', padding: '0.25rem 0.5rem', display: 'flex', gap: '0.3rem', alignItems: 'center' }}>
      <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.52rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--c-mid)' }}>{label}</span>
      <span style={{ fontFamily: 'var(--font-body)', fontSize: '0.75rem', fontWeight: 700 }}>{value}</span>
    </div>
  )
}
