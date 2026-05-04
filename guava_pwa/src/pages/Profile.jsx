// src/pages/Profile.jsx
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'
import { submitFeedback } from '../services/api'

const LANG_LABELS = { en: 'English', hi: 'हिन्दी', mr: 'मराठी', bn: 'বাংলা', ta: 'தமிழ்', ml: 'മലയാളം' }

export default function Profile() {
  const { farmer, updateFarmer, logout } = useFarmer()
  const navigate = useNavigate()
  const [saved, setSaved] = useState(false)
  const [form, setForm] = useState({ ...farmer })

  const handleSave = () => {
    updateFarmer(form)
    setSaved(true)
    setTimeout(() => setSaved(false), 2000)
  }

  return (
    <div className="page-enter">
      <div style={{ background: 'var(--c-dark)', borderBottom: 'var(--border-thick)', borderColor: 'var(--c-mid)', padding: '2rem 0' }}>
        <div className="container">
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.2em', color: 'var(--c-accent)', marginBottom: '0.5rem' }}>Account</div>
          <h2 style={{ color: 'var(--c-white)' }}>FARMER<br /><span style={{ color: 'var(--c-accent)' }}>PROFILE</span></h2>
        </div>
      </div>

      <div className="container" style={{ padding: '2rem 1.5rem', maxWidth: '600px' }}>
        {/* ID card */}
        <div style={{ background: 'var(--c-mid)', border: 'var(--border)', padding: '1.5rem', marginBottom: '2rem', boxShadow: 'var(--shadow)' }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.5rem', color: 'var(--c-white)' }}>{farmer.name}</div>
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.7rem', color: 'var(--c-muted)', marginTop: '0.3rem' }}>{farmer.id}</div>
          <div style={{ display: 'flex', gap: '1rem', marginTop: '1rem', flexWrap: 'wrap' }}>
            {farmer.district && <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', color: 'var(--c-white)', background: 'var(--c-dark)', padding: '0.2rem 0.6rem', border: '1px solid var(--c-accent)' }}>📍 {farmer.district}</span>}
            {farmer.language && <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', color: 'var(--c-white)', background: 'var(--c-dark)', padding: '0.2rem 0.6rem', border: '1px solid var(--c-accent)' }}>🗣 {LANG_LABELS[farmer.language]}</span>}
            {farmer.farmSize && <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', color: 'var(--c-white)', background: 'var(--c-dark)', padding: '0.2rem 0.6rem', border: '1px solid var(--c-accent)' }}>🌾 {farmer.farmSize} acres</span>}
          </div>
        </div>

        {/* Edit form */}
        <div style={{ border: 'var(--border)', background: 'var(--c-white)', padding: '1.5rem', marginBottom: '1.5rem', boxShadow: 'var(--shadow)' }}>
          <h4 style={{ marginBottom: '1.5rem', fontFamily: 'var(--font-display)', fontSize: '0.85rem' }}>EDIT DETAILS</h4>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>Name</label>
              <input className="input" value={form.name || ''} onChange={e => setForm(f => ({...f, name: e.target.value}))} />
            </div>
            <div>
              <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>District</label>
              <input className="input" value={form.district || ''} onChange={e => setForm(f => ({...f, district: e.target.value}))} />
            </div>
            <div>
              <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>Language</label>
              <select className="input" value={form.language || 'en'} onChange={e => setForm(f => ({...f, language: e.target.value}))}>
                {Object.entries(LANG_LABELS).map(([code, label]) => <option key={code} value={code}>{label}</option>)}
              </select>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div>
                <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>Farm Size (acres)</label>
                <input className="input" type="number" value={form.farmSize || ''} onChange={e => setForm(f => ({...f, farmSize: e.target.value}))} />
              </div>
              <div>
                <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>Experience (years)</label>
                <input className="input" type="number" value={form.experience || ''} onChange={e => setForm(f => ({...f, experience: e.target.value}))} />
              </div>
            </div>
          </div>

          <button className="btn btn-full" style={{ marginTop: '1.5rem', background: saved ? 'var(--c-success)' : 'var(--c-dark)' }} onClick={handleSave}>
            {saved ? '✓ Saved!' : 'Save Changes'}
          </button>
        </div>

        {/* Logout */}
        <button className="btn btn-outline btn-full" style={{ borderColor: 'var(--c-error)', color: 'var(--c-error)' }} onClick={() => { logout(); navigate('/login') }}>
          Logout / Switch Farmer
        </button>
      </div>
    </div>
  )
}
