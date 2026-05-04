// src/pages/Home.jsx
import { useNavigate } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'

const DISEASES = [
  { name: 'Anthracnose',       emoji: '🟤', risk: 'HIGH' },
  { name: 'Canker',            emoji: '🔴', risk: 'HIGH' },
  { name: 'Algal Spot',        emoji: '🟢', risk: 'MED'  },
  { name: 'Citrus Canker',     emoji: '🟠', risk: 'HIGH' },
  { name: 'Red Rust',          emoji: '🔴', risk: 'MED'  },
  { name: 'Scab',              emoji: '⚫', risk: 'MED'  },
  { name: 'Spiraling Whitefly',emoji: '⚪', risk: 'LOW'  },
  { name: 'Dot',               emoji: '🟡', risk: 'LOW'  },
  { name: 'Insect Bite',       emoji: '🟤', risk: 'LOW'  },
  { name: 'Scorch',            emoji: '🔥', risk: 'MED'  },
  { name: 'Black Mold',        emoji: '⚫', risk: 'HIGH' },
  { name: 'Rust',              emoji: '🟠', risk: 'MED'  },
  { name: 'Multiple',          emoji: '⚠️',  risk: 'HIGH' },
  { name: 'YLD',               emoji: '🟡', risk: 'HIGH' },
  { name: 'Stylerendroot',     emoji: '🟤', risk: 'MED'  },
  { name: 'Healthy',           emoji: '✅', risk: 'NONE' },
]

const TESTIMONIALS = [
  { name: 'Ramesh Patil', location: 'Nashik, Maharashtra', quote: 'My entire orchard had a disease I could not identify for months. GuavaMD told me in 10 seconds and the remedy worked within a week.' },
  { name: 'Sunita Devi', location: 'Lucknow, UP', quote: 'Hindi mein jawab milta hai, bahut accha lagta hai. Mujhe doctor ke paas jaane ki zaroorat nahi.' },
  { name: 'Arjun Krishnan', location: 'Coimbatore, Tamil Nadu', quote: 'The Tamil language support is excellent. The app correctly identified Anthracnose on my farm during monsoon season.' },
]

const STEPS = [
  { num: '01', title: 'Take a Photo', desc: 'Photograph any guava leaf or fruit showing abnormal symptoms. Works in sunlight or shade.' },
  { num: '02', title: 'AI Analyses', desc: 'Our ensemble model (two neural networks combined) analyses the image in under 2 seconds on any device.' },
  { num: '03', title: 'Get Treatment', desc: 'Receive the disease name, confidence level, organic and chemical remedies in your language.' },
]

const STATS = [
  { value: '16', label: 'Disease Classes' },
  { value: '97%', label: 'Ensemble Accuracy' },
  { value: '<2s', label: 'Detection Speed' },
  { value: '6', label: 'Indian Languages' },
]

export default function Home() {
  const { farmer } = useFarmer()
  const navigate = useNavigate()

  return (
    <div className="page-enter">
      {/* ── TICKER ──────────────────────────────────────────────── */}
      <div className="ticker">
        <div className="ticker-track">
          {Array(2).fill([
            '✦ Guava Disease Detection',
            '✦ 16 Disease Classes',
            '✦ Real-time AI Analysis',
            '✦ 6 Indian Languages',
            '✦ Free for Farmers',
            '✦ Works Offline',
            '✦ 97% Accuracy',
            '✦ Instant Treatment Advice',
          ]).flat().map((t, i) => <span key={i} className="ticker-item">{t}</span>)}
        </div>
      </div>

      {/* ── HERO ────────────────────────────────────────────────── */}
      <section style={{ background: 'var(--c-dark)', borderBottom: 'var(--border-thick)', borderColor: 'var(--c-mid)', padding: '4rem 0 3rem' }}>
        <div className="container">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '2rem', alignItems: 'end' }}>
            <div>
              <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.2em', color: 'var(--c-accent)', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ width: '2rem', height: '2px', background: 'var(--c-accent)', display: 'inline-block' }}></span>
                AI Agricultural System
              </div>
              <h1 style={{ color: 'var(--c-white)', marginBottom: '1.5rem' }}>
                GUAVA<br />
                <span style={{ color: 'var(--c-accent)' }}>DISEASE</span><br />
                DETECTION
              </h1>
              <p style={{ color: 'var(--c-muted)', maxWidth: '480px', fontSize: '1rem', marginBottom: '2rem' }}>
                Upload a photo of your guava leaf or fruit. Our AI detects diseases instantly and gives you treatment advice in Hindi, Marathi, Bengali, Tamil, or Malayalam.
              </p>
              <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                <button className="btn btn-lg" style={{ background: 'var(--c-accent)', borderColor: 'var(--c-accent)', boxShadow: '6px 6px 0 var(--c-muted)' }} onClick={() => navigate('/scan')}>
                  → Scan Now
                </button>
                <button className="btn btn-outline btn-lg" style={{ color: 'var(--c-muted)', borderColor: 'var(--c-mid)' }} onClick={() => navigate('/chat')}>
                  Ask AI Agent
                </button>
              </div>
            </div>

            {/* Stats block — desktop only */}
            <div className="hide-mobile" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2px', border: '3px solid var(--c-mid)' }}>
              {STATS.map(({ value, label }) => (
                <div key={label} style={{ background: 'var(--c-mid)', padding: '1.5rem 2rem', borderRight: '2px solid var(--c-dark)', borderBottom: '2px solid var(--c-dark)', textAlign: 'center' }}>
                  <div style={{ fontFamily: 'var(--font-display)', fontSize: '2rem', color: 'var(--c-white)' }}>{value}</div>
                  <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-muted)', marginTop: '0.25rem' }}>{label}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Greeting bar */}
          <div style={{ marginTop: '2.5rem', borderTop: '2px solid var(--c-mid)', paddingTop: '1.2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
            <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.75rem', color: 'var(--c-muted)' }}>
              Welcome back, <span style={{ color: 'var(--c-white)' }}>{farmer?.name}</span>
              {farmer?.district && <> · <span style={{ color: 'var(--c-accent)' }}>{farmer.district}</span></>}
            </div>
            <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', color: 'var(--c-mid)' }}>
              ID: {farmer?.id}
            </div>
          </div>
        </div>
      </section>

      {/* ── HOW IT WORKS ────────────────────────────────────────── */}
      <section className="section" style={{ background: 'var(--c-bg)', borderBottom: 'var(--border-thick)' }}>
        <div className="container">
          <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', marginBottom: '3rem', flexWrap: 'wrap', gap: '1rem' }}>
            <h2>HOW IT<br /><span style={{ color: 'var(--c-mid)' }}>WORKS</span></h2>
            <p style={{ maxWidth: '320px', color: 'var(--c-mid)' }}>Three simple steps — no farming expertise required.</p>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '0' }}>
            {STEPS.map((step, i) => (
              <div key={step.num} style={{
                padding: '2.5rem',
                borderLeft: i > 0 ? 'var(--border)' : 'none',
                borderRight: 'var(--border)',
                background: i === 1 ? 'var(--c-dark)' : 'var(--c-white)',
                color: i === 1 ? 'var(--c-white)' : 'var(--c-dark)',
                border: 'var(--border)',
                boxShadow: i === 1 ? '8px 8px 0 var(--c-mid)' : '6px 6px 0 var(--c-dark)',
                position: 'relative',
                zIndex: i === 1 ? 1 : 0,
              }}>
                <div style={{ fontFamily: 'var(--font-display)', fontSize: '3.5rem', color: i === 1 ? 'var(--c-accent)' : 'var(--c-muted)', lineHeight: 1, marginBottom: '1.5rem' }}>{step.num}</div>
                <h3 style={{ color: 'inherit', marginBottom: '0.8rem', fontSize: '1.3rem' }}>{step.title}</h3>
                <p style={{ color: i === 1 ? 'var(--c-muted)' : 'var(--c-mid)', fontSize: '0.88rem' }}>{step.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── DISEASES GRID ────────────────────────────────────────── */}
      <section className="section" style={{ background: 'var(--c-mid)', borderBottom: 'var(--border-thick)' }}>
        <div className="container">
          <div style={{ marginBottom: '3rem' }}>
            <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.2em', color: 'var(--c-muted)', marginBottom: '0.5rem' }}>
              Full Coverage
            </div>
            <h2 style={{ color: 'var(--c-white)' }}>16 DISEASES<br /><span style={{ color: 'var(--c-muted)' }}>DETECTED</span></h2>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '0.5rem' }}>
            {DISEASES.map((d) => (
              <div key={d.name} style={{
                background: d.risk === 'NONE' ? 'var(--c-success)' : d.risk === 'HIGH' ? 'var(--c-dark)' : 'var(--c-bg)',
                color: d.risk === 'NONE' || d.risk === 'HIGH' ? 'var(--c-white)' : 'var(--c-dark)',
                border: '2px solid var(--c-dark)',
                padding: '0.8rem 1rem',
                display: 'flex',
                alignItems: 'center',
                gap: '0.6rem',
              }}>
                <span style={{ fontSize: '1.2rem' }}>{d.emoji}</span>
                <div>
                  <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.7rem', fontWeight: 700 }}>{d.name}</div>
                  <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.55rem', textTransform: 'uppercase', letterSpacing: '0.1em', opacity: 0.7 }}>{d.risk} RISK</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── BENEFITS ─────────────────────────────────────────────── */}
      <section className="section" style={{ background: 'var(--c-white)', borderBottom: 'var(--border-thick)' }}>
        <div className="container">
          <h2 style={{ marginBottom: '3rem' }}>WHY FARMERS<br /><span style={{ color: 'var(--c-mid)' }}>TRUST US</span></h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1rem' }}>
            {[
              { icon: '⚡', title: 'Under 2 Seconds', desc: 'Faster than calling a KVK officer. Results appear before you lower your phone.' },
              { icon: '🎯', title: '97% Accuracy', desc: 'Trained on thousands of real guava farm images from multiple Indian states.' },
              { icon: '🗣️', title: '6 Indian Languages', desc: 'English, Hindi, Marathi, Bengali, Tamil, Malayalam. Results in your mother tongue.' },
              { icon: '📵', title: 'Works Offline', desc: 'Prediction history is cached. Review past diagnoses even without internet.' },
              { icon: '💰', title: 'Free for Small Farmers', desc: 'No subscription. No hidden charges. Designed for farms under 10 acres.' },
              { icon: '🌿', title: 'Organic Remedies First', desc: 'Every recommendation lists organic treatment before chemical alternatives.' },
            ].map(({ icon, title, desc }) => (
              <div key={title} style={{ border: 'var(--border)', padding: '1.5rem', background: 'var(--c-bg)', boxShadow: '4px 4px 0 var(--c-muted)' }}>
                <div style={{ fontSize: '2rem', marginBottom: '0.8rem' }}>{icon}</div>
                <h4 style={{ marginBottom: '0.5rem', fontFamily: 'var(--font-display)', fontSize: '0.85rem', letterSpacing: '0.03em' }}>{title}</h4>
                <p style={{ fontSize: '0.82rem', color: 'var(--c-mid)' }}>{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── TESTIMONIALS ─────────────────────────────────────────── */}
      <section className="section" style={{ background: 'var(--c-dark)', borderBottom: 'var(--border-thick)', borderColor: 'var(--c-mid)' }}>
        <div className="container">
          <h2 style={{ color: 'var(--c-white)', marginBottom: '3rem' }}>FARMER<br /><span style={{ color: 'var(--c-accent)' }}>STORIES</span></h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1rem' }}>
            {TESTIMONIALS.map((t, i) => (
              <div key={i} style={{
                border: '3px solid var(--c-mid)',
                padding: '2rem',
                background: i === 0 ? 'var(--c-mid)' : 'transparent',
                boxShadow: i === 0 ? '8px 8px 0 var(--c-accent)' : 'none',
              }}>
                <div style={{ fontFamily: 'var(--font-display)', fontSize: '3rem', color: 'var(--c-accent)', lineHeight: 1, marginBottom: '1rem' }}>"</div>
                <p style={{ color: 'var(--c-white)', fontSize: '0.9rem', fontStyle: 'italic', marginBottom: '1.5rem' }}>{t.quote}</p>
                <div style={{ borderTop: '2px solid var(--c-mid)', paddingTop: '1rem' }}>
                  <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.7rem', color: 'var(--c-white)', fontWeight: 700 }}>{t.name}</div>
                  <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', color: 'var(--c-muted)' }}>{t.location}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA ──────────────────────────────────────────────────── */}
      <section style={{ background: 'var(--c-accent)', borderBottom: 'var(--border-thick)', padding: '4rem 0' }}>
        <div className="container text-center">
          <h2 style={{ color: 'var(--c-dark)', marginBottom: '1rem' }}>YOUR CROP<br />NEEDS ATTENTION</h2>
          <p style={{ color: 'var(--c-dark)', marginBottom: '2rem', fontSize: '1rem' }}>Don't wait until disease spreads to neighbouring trees. Scan now — it's free.</p>
          <button className="btn btn-lg" style={{ background: 'var(--c-dark)', boxShadow: '6px 6px 0 var(--c-mid)' }} onClick={() => navigate('/scan')}>
            → Start Free Scan
          </button>
        </div>
      </section>

      {/* ── CONTACT ──────────────────────────────────────────────── */}
      <section className="section-sm" style={{ background: 'var(--c-bg)', borderBottom: 'var(--border)' }}>
        <div className="container">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '2rem' }}>
            <div>
              <div style={{ fontFamily: 'var(--font-display)', fontSize: '1rem', marginBottom: '0.5rem' }}>GUAVA<span style={{ color: 'var(--c-mid)' }}>MD</span></div>
              <p style={{ fontSize: '0.8rem', color: 'var(--c-mid)' }}>AI-powered guava disease detection for Indian farmers.</p>
            </div>
            <div>
              <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.8rem' }}>Help & Support</div>
              <div style={{ fontFamily: 'var(--font-body)', fontSize: '0.8rem', color: 'var(--c-mid)', lineHeight: 2 }}>
                KVK Helpline: 1800-180-1551<br />
                Email: support@guavamd.in<br />
                WhatsApp: +91-9999-GUAVA
              </div>
            </div>
            <div>
              <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.8rem' }}>Supported Seasons</div>
              <div style={{ fontFamily: 'var(--font-body)', fontSize: '0.8rem', color: 'var(--c-mid)', lineHeight: 2 }}>
                Ambe Bahar: Feb – Jun<br />
                Mrig Bahar: Jun – Nov<br />
                Hasta Bahar: Oct – Feb
              </div>
            </div>
          </div>
          <div style={{ borderTop: 'var(--border)', marginTop: '2rem', paddingTop: '1rem', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
            <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', color: 'var(--c-muted)' }}>© 2026 GuavaMD. All rights reserved.</span>
            <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', color: 'var(--c-muted)' }}>Privacy Policy · Terms of Use</span>
          </div>
        </div>
      </section>
    </div>
  )
}
