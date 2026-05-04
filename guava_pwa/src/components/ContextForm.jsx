// src/components/ContextForm.jsx
// Small form to capture farmer context: how long symptoms, which part affected.
// Props:
//   values     = { durationDays, affectedPart }
//   onChange   = (field, value) => void
//   compact    = bool (horizontal layout for inline use)

const DURATIONS = [
  { value: 1,  label: '1-2 days'  },
  { value: 3,  label: '3-5 days'  },
  { value: 7,  label: '6-10 days' },
  { value: 11, label: '>10 days'  },
]

const PARTS = [
  { value: 'Leaves', emoji: '🍃' },
  { value: 'Fruits', emoji: '🍈' },
  { value: 'Both',   emoji: '🌿' },
]

export default function ContextForm({ values, onChange, compact = false }) {
  const { durationDays = 0, affectedPart = '' } = values

  if (compact) {
    return (
      <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
        {/* Duration */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.62rem', textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--c-mid)', whiteSpace: 'nowrap' }}>
            Since:
          </span>
          <select
            className="input"
            style={{ padding: '0.3rem 0.6rem', fontSize: '0.75rem', width: 'auto' }}
            value={durationDays}
            onChange={e => onChange('durationDays', Number(e.target.value))}
          >
            <option value={0}>— days</option>
            {DURATIONS.map(d => <option key={d.value} value={d.value}>{d.label}</option>)}
          </select>
        </div>
        {/* Affected part */}
        <div style={{ display: 'flex', gap: '0.25rem' }}>
          {PARTS.map(p => (
            <button key={p.value} type="button" onClick={() => onChange('affectedPart', p.value)}
              style={{
                padding: '0.3rem 0.6rem', fontSize: '0.72rem',
                border: affectedPart === p.value ? '2px solid var(--c-dark)' : '2px solid var(--c-muted)',
                background: affectedPart === p.value ? 'var(--c-dark)' : 'transparent',
                color: affectedPart === p.value ? 'var(--c-white)' : 'var(--c-mid)',
                cursor: 'pointer', fontFamily: 'var(--font-body)',
              }}>
              {p.emoji} {p.value}
            </button>
          ))}
        </div>
      </div>
    )
  }

  // Full card version
  return (
    <div style={{ border: 'var(--border)', background: 'var(--c-white)', padding: '1.2rem', boxShadow: '4px 4px 0 var(--c-muted)' }}>
      <div style={{ fontFamily: 'var(--font-display)', fontSize: '0.75rem', letterSpacing: '0.03em', marginBottom: '1rem', borderBottom: '2px solid var(--c-muted)', paddingBottom: '0.6rem' }}>
        FARM CONTEXT
      </div>

      {/* Duration */}
      <div style={{ marginBottom: '1rem' }}>
        <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.62rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.4rem' }}>
          Since how many days have you noticed this problem?
        </label>
        <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
          {DURATIONS.map(d => (
            <button key={d.value} type="button" onClick={() => onChange('durationDays', d.value)}
              style={{
                padding: '0.4rem 0.8rem',
                border: durationDays === d.value ? '2px solid var(--c-dark)' : '2px solid var(--c-muted)',
                background: durationDays === d.value ? 'var(--c-dark)' : 'var(--c-bg)',
                color: durationDays === d.value ? 'var(--c-white)' : 'var(--c-mid)',
                fontFamily: 'var(--font-body)', fontSize: '0.78rem',
                cursor: 'pointer',
                boxShadow: durationDays === d.value ? '2px 2px 0 var(--c-mid)' : 'none',
                transition: 'all 0.1s',
              }}>
              {d.label}
            </button>
          ))}
        </div>
      </div>

      {/* Affected part */}
      <div>
        <label style={{ fontFamily: 'var(--font-ui)', fontSize: '0.62rem', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: '0.4rem' }}>
          Which part is affected?
        </label>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          {PARTS.map(p => (
            <button key={p.value} type="button" onClick={() => onChange('affectedPart', p.value)}
              style={{
                flex: 1, padding: '0.7rem 0.5rem', textAlign: 'center',
                border: affectedPart === p.value ? '3px solid var(--c-dark)' : '2px solid var(--c-muted)',
                background: affectedPart === p.value ? 'var(--c-mid)' : 'var(--c-bg)',
                color: affectedPart === p.value ? 'var(--c-white)' : 'var(--c-dark)',
                fontFamily: 'var(--font-body)', fontSize: '0.8rem',
                cursor: 'pointer',
                boxShadow: affectedPart === p.value ? '3px 3px 0 var(--c-dark)' : 'none',
                transition: 'all 0.1s',
              }}>
              <div style={{ fontSize: '1.3rem', marginBottom: '0.2rem' }}>{p.emoji}</div>
              {p.value}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
