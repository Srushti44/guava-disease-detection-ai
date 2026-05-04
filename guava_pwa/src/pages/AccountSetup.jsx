// src/pages/AccountSetup.jsx
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'

const DISTRICTS = [
  'Lucknow','Prayagraj','Varanasi','Agra','Meerut','Kanpur',
  'West Bengal','Maharashtra','Tamil Nadu','Punjab','Kerala',
  'Nashik','Pune','Nagpur','Kolkata','Chennai','Coimbatore',
  'Patna','Ranchi','Bhopal','Indore','Jaipur','Jodhpur',
  'Hyderabad','Bengaluru','Mysuru','Mangaluru','Kochi','Thrissur',
  'Other'
]

const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिन्दी (Hindi)' },
  { code: 'mr', label: 'मराठी (Marathi)' },
  { code: 'bn', label: 'বাংলা (Bengali)' },
  { code: 'ta', label: 'தமிழ் (Tamil)' },
  { code: 'ml', label: 'മലയാളം (Malayalam)' },
]

export default function AccountSetup() {
  const { farmer, updateFarmer } = useFarmer()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    district: farmer?.district || '',
    language: farmer?.language || 'en',
    phone: '',
    experience: '',
    farmSize: '',
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    updateFarmer({
      district: form.district,
      language: form.language,
      phone: form.phone,
      experience: form.experience,
      farmSize: form.farmSize,
      setupDone: true,
    })
    navigate('/')
  }

  return (
    <div style={{ minHeight: '100vh', background: 'var(--c-bg)', padding: '2rem' }}>
      <div style={{ maxWidth: '560px', margin: '0 auto' }}>
        {/* Header */}
        <div style={{ borderBottom: 'var(--border-thick)', paddingBottom: '1.5rem', marginBottom: '2rem' }}>
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.15em', color: 'var(--c-mid)', marginBottom: '0.5rem' }}>
            Step 1 of 1
          </div>
          <h1 style={{ fontSize: 'clamp(1.8rem, 5vw, 2.5rem)' }}>SETUP YOUR FARM</h1>
          <p className="text-muted mt-2">This helps us give you location-aware, language-specific advice.</p>
        </div>

        <form onSubmit={handleSubmit}>
          {/* District */}
          <div style={{ marginBottom: '1.5rem' }}>
            <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.4rem' }}>
              District / Region *
            </label>
            <select className="input" value={form.district} onChange={e => setForm(f => ({...f, district: e.target.value}))} required>
              <option value="">Select your district</option>
              {DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>

          {/* Language */}
          <div style={{ marginBottom: '1.5rem' }}>
            <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.4rem' }}>
              Preferred Language *
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem' }}>
              {LANGUAGES.map(({ code, label }) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setForm(f => ({...f, language: code}))}
                  style={{
                    padding: '0.7rem',
                    border: form.language === code ? '3px solid var(--c-dark)' : '2px solid var(--c-muted)',
                    background: form.language === code ? 'var(--c-dark)' : 'var(--c-white)',
                    color: form.language === code ? 'var(--c-white)' : 'var(--c-dark)',
                    fontFamily: 'var(--font-body)',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    boxShadow: form.language === code ? '3px 3px 0 var(--c-mid)' : 'none',
                    transition: 'all 0.1s'
                  }}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* Optional fields */}
          <div style={{ borderTop: '2px solid var(--c-muted)', paddingTop: '1.5rem', marginBottom: '1.5rem' }}>
            <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-mid)', marginBottom: '1rem' }}>
              Optional Details
            </div>
            <div className="grid-2" style={{ gap: '1rem' }}>
              <div>
                <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>Phone</label>
                <input className="input" type="tel" placeholder="+91 XXXXXXXXXX" value={form.phone} onChange={e => setForm(f => ({...f, phone: e.target.value}))} />
              </div>
              <div>
                <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>Farm Size (acres)</label>
                <input className="input" type="number" placeholder="e.g. 5" value={form.farmSize} onChange={e => setForm(f => ({...f, farmSize: e.target.value}))} />
              </div>
              <div>
                <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.3rem' }}>Farming Experience (years)</label>
                <input className="input" type="number" placeholder="e.g. 12" value={form.experience} onChange={e => setForm(f => ({...f, experience: e.target.value}))} />
              </div>
            </div>
          </div>

          <button type="submit" className="btn btn-full btn-lg">
            Save & Enter GuavaMD →
          </button>
        </form>
      </div>
    </div>
  )
}
