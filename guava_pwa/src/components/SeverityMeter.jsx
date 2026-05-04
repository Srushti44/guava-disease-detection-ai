// src/components/SeverityMeter.jsx
// Displays HSV severity analysis result as a visual meter.
// Props: severity = { percentage, level, level_en, lesion_pixels, leaf_pixels, mask_base64 }

export default function SeverityMeter({ severity, compact = false }) {
  if (!severity) return null

  const pct   = Math.min(Math.max(severity.percentage || 0, 0), 100)
  const level = severity.level_en || severity.level || 'unknown'

  const COLOURS = {
    minimal:  { bar: '#2E7D32', bg: '#E8F5E9', text: '#1B5E20', label: 'MINIMAL'  },
    mild:     { bar: '#558B2F', bg: '#F1F8E9', text: '#33691E', label: 'MILD'     },
    moderate: { bar: '#E65100', bg: '#FFF3E0', text: '#BF360C', label: 'MODERATE' },
    severe:   { bar: '#C62828', bg: '#FFEBEE', text: '#B71C1C', label: 'SEVERE'   },
    critical: { bar: '#6A0000', bg: '#FF8A80', text: '#FFFFFF', label: 'CRITICAL' },
    unknown:  { bar: '#9B72CF', bg: '#F4EFFA', text: '#532B88', label: 'UNKNOWN'  },
  }
  const c = COLOURS[level] || COLOURS.unknown

  if (compact) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
        <div style={{ flex: 1, height: '6px', background: 'var(--c-muted)', border: '1px solid var(--c-dark)' }}>
          <div style={{ width: `${pct}%`, height: '100%', background: c.bar, transition: 'width 0.6s ease' }} />
        </div>
        <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', fontWeight: 700, color: c.bar, whiteSpace: 'nowrap' }}>
          {pct.toFixed(1)}% {c.label}
        </span>
      </div>
    )
  }

  return (
    <div style={{
      border: 'var(--border)',
      background: c.bg,
      padding: '1.2rem',
      boxShadow: `4px 4px 0 ${c.bar}`,
    }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.8rem' }}>
        <div>
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', textTransform: 'uppercase', letterSpacing: '0.12em', color: c.text, opacity: 0.7 }}>
            Infection Severity
          </div>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: '1rem', color: c.text, letterSpacing: '0.02em' }}>
            {c.label}
          </div>
        </div>
        <div style={{ fontFamily: 'var(--font-display)', fontSize: '2rem', color: c.bar, lineHeight: 1 }}>
          {pct.toFixed(1)}<span style={{ fontSize: '1rem' }}>%</span>
        </div>
      </div>

      {/* Progress bar */}
      <div style={{ height: '12px', background: 'rgba(0,0,0,0.12)', border: `2px solid ${c.bar}`, marginBottom: '0.6rem' }}>
        <div style={{
          width: `${pct}%`,
          height: '100%',
          background: c.bar,
          transition: 'width 0.8s ease',
          position: 'relative',
        }}>
          {pct > 8 && (
            <span style={{
              position: 'absolute', right: '4px', top: '50%',
              transform: 'translateY(-50%)',
              fontFamily: 'var(--font-ui)', fontSize: '0.5rem',
              color: '#fff', whiteSpace: 'nowrap',
            }}>
              {pct.toFixed(0)}%
            </span>
          )}
        </div>
      </div>

      {/* Pixel stats */}
      <div style={{ display: 'flex', gap: '1rem', fontFamily: 'var(--font-ui)', fontSize: '0.6rem', color: c.text, opacity: 0.75 }}>
        <span>Lesion: {(severity.lesion_pixels || 0).toLocaleString()} px</span>
        <span>Leaf: {(severity.leaf_pixels || 0).toLocaleString()} px</span>
      </div>

      {/* Mask image preview */}
      {severity.mask_base64 && (
        <div style={{ marginTop: '0.8rem' }}>
          <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: c.text, opacity: 0.7, marginBottom: '0.3rem' }}>
            Lesion Overlay (red = affected)
          </div>
          <img
            src={`data:image/png;base64,${severity.mask_base64}`}
            alt="Severity mask overlay"
            style={{
              width: '100%', maxHeight: '180px',
              objectFit: 'contain',
              border: `2px solid ${c.bar}`,
            }}
          />
        </div>
      )}

      {/* Urgency message */}
      <div style={{
        marginTop: '0.8rem', padding: '0.6rem',
        background: 'rgba(0,0,0,0.06)',
        border: `1px solid ${c.bar}`,
        fontFamily: 'var(--font-body)', fontSize: '0.78rem', color: c.text,
      }}>
        {URGENCY_MSG[level] || ''}
      </div>
    </div>
  )
}

const URGENCY_MSG = {
  minimal:  '✅ Very early stage. Preventive spray is sufficient.',
  mild:     '⚠ Early infection. Treat within 3-5 days to stop spread.',
  moderate: '🟠 Moderate infection. Treat within 48 hours. Remove badly affected material.',
  severe:   '🔴 Severe infection. Treat immediately. Remove and destroy infected leaves/branches.',
  critical: '🚨 Critical (>60% affected). Emergency treatment. Consider branch removal.',
  unknown:  'ℹ Severity could not be determined from this image.',
}
