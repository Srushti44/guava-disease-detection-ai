// src/pages/Chat.jsx — updated with full context (duration, affected_part, severity)

import { useState, useRef, useEffect } from 'react'
import { useLocation } from 'react-router-dom'
import { useFarmer } from '../hooks/useFarmer'
import { chatWithAgent } from '../services/api'
import ContextForm from '../components/ContextForm'
import SeverityMeter from '../components/SeverityMeter'

const LANG_LABELS = { en: 'English', hi: 'हिन्दी', mr: 'मराठी', bn: 'বাংলা', ta: 'தமிழ்', ml: 'മലയാളം' }
const BASE_URL    = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const SUGGESTED = {
  en: ['How much fungicide should I mix?', 'When is the best time to spray?', 'Any organic alternatives?', 'How long to recover?', 'Should I remove infected leaves?'],
  hi: ['कितना फंगीसाइड मिलाऊँ?', 'कब स्प्रे करें?', 'जैविक उपाय क्या हैं?', 'ठीक होने में कितना समय लगेगा?'],
  mr: ['किती फंगीसाइड मिसळावे?', 'फवारणी केव्हा करावी?', 'सेंद्रिय उपाय काय आहेत?'],
  bn: ['কতটুকু ছত্রাকনাশক মেশাব?', 'কখন স্প্রে করব?', 'জৈব বিকল্প কী?'],
  ta: ['எவ்வளவு பூஞ்சைக்கொல்லி கலைக்க வேண்டும்?', 'எப்போது தெளிக்க வேண்டும்?'],
  ml: ['എത്ര ഫംഗിസൈഡ് ചേർക്കണം?', 'എപ്പോൾ സ്പ്രേ ചെയ്യണം?'],
}

export default function Chat() {
  const { farmer }  = useFarmer()
  const location    = useLocation()
  const bottomRef   = useRef()
  const state       = location.state || {}

  const [context, setContext] = useState({
    disease:       state.disease      || 'Unknown',
    confidence:    state.confidence   || 0,
    variety:       state.variety      || 'Unknown',
    season:        state.season       || 'Unknown',
    durationDays:  state.durationDays || 0,
    affectedPart:  state.affectedPart || '',
    district:      state.district     || farmer?.district || 'Unknown',
    severityPct:   state.severityPct  || 0,
    severityLevel: state.severityLevel|| 'unknown',
  })

  const [messages,  setMessages]  = useState([{
    role: 'assistant',
    content: state.disease
      ? `I see you scanned for ${state.disease} (${((state.confidence || 0) * 100).toFixed(0)}% confidence). What would you like to know?`
      : "Hello! I'm GuavaMD. Upload a scan first, or ask me any guava farming question.",
    time: now(),
  }])

  const [input,        setInput]        = useState('')
  const [language,     setLanguage]     = useState(farmer?.language || 'en')
  const [loading,      setLoading]      = useState(false)
  const [voiceEnabled, setVoiceEnabled] = useState(false)
  const [listening,    setListening]    = useState(false)
  const [showContext,  setShowContext]  = useState(false)

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const handleContextChange = (field, value) => setContext(c => ({ ...c, [field]: value }))

  const sendMessage = async (text) => {
    const q = (text || input).trim()
    if (!q || loading) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: q, time: now() }])
    setLoading(true)
    try {
      const res = await chatWithAgent({
        question:      q,
        disease:       context.disease,
        confidence:    context.confidence,
        variety:       context.variety,
        season:        context.season,
        language,
        generateVoice: voiceEnabled,
        durationDays:  context.durationDays,
        affectedPart:  context.affectedPart || 'Unknown',
        district:      context.district,
        severityPct:   context.severityPct,
        severityLevel: context.severityLevel,
      })
      setMessages(prev => [...prev, {
        role:      'assistant',
        content:   res.answer,
        source:    res.source,
        voice_url: res.voice_url,
        time:      now(),
      }])
      if (res.voice_url && voiceEnabled) {
        new Audio(`${BASE_URL}/files/voice/${res.voice_url.split('/').pop()}`).play().catch(() => {})
      }
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', content: `Error: ${err.message}`, isError: true, time: '' }])
    } finally { setLoading(false) }
  }

  const startListening = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SR) { alert('Speech recognition not supported in this browser.'); return }
    const r = new SR()
    r.lang = { en:'en-IN', hi:'hi-IN', mr:'mr-IN', bn:'bn-IN', ta:'ta-IN', ml:'ml-IN' }[language] || 'en-IN'
    r.onstart = () => setListening(true)
    r.onend   = () => setListening(false)
    r.onresult = (e) => setInput(e.results[0][0].transcript)
    r.start()
  }

  const suggestions = SUGGESTED[language] || SUGGESTED['en']

  return (
    <div className="page-enter" style={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>

      {/* Header */}
      <div style={{ background: 'var(--c-dark)', borderBottom: 'var(--border-thick)', borderColor: 'var(--c-mid)', padding: '1.2rem 0', flexShrink: 0 }}>
        <div className="container">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.8rem' }}>
            <div>
              <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.2em', color: 'var(--c-accent)', marginBottom: '0.2rem' }}>
                Groq · {context.disease !== 'Unknown' ? context.disease : 'No scan yet'}
              </div>
              <h3 style={{ color: 'var(--c-white)', fontSize: '1.1rem' }}>GUAVAMD AGENT</h3>
            </div>
            <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', alignItems: 'center' }}>
              <select value={language} onChange={e => setLanguage(e.target.value)}
                className="input" style={{ width: 'auto', padding: '0.35rem 0.7rem', fontSize: '0.72rem', background: 'var(--c-mid)', color: 'var(--c-white)', borderColor: 'var(--c-accent)' }}>
                {Object.entries(LANG_LABELS).map(([c, l]) => <option key={c} value={c}>{l}</option>)}
              </select>
              <button onClick={() => setVoiceEnabled(v => !v)} className="btn btn-sm"
                style={{ background: voiceEnabled ? 'var(--c-accent)' : 'transparent', borderColor: 'var(--c-accent)', color: voiceEnabled ? 'var(--c-white)' : 'var(--c-accent)', padding: '0.35rem 0.7rem' }}>
                {voiceEnabled ? '🔊' : '🔇'}
              </button>
              <button onClick={() => setShowContext(v => !v)} className="btn btn-sm"
                style={{ background: showContext ? 'var(--c-mid)' : 'transparent', borderColor: 'var(--c-mid)', color: 'var(--c-muted)', padding: '0.35rem 0.7rem' }}>
                ⚙ Context
              </button>
            </div>
          </div>

          {/* Context panel */}
          {showContext && (
            <div style={{ marginTop: '1rem', padding: '1rem', border: '2px solid var(--c-mid)', background: 'var(--c-bg)' }}>
              <ContextForm values={{ durationDays: context.durationDays, affectedPart: context.affectedPart }} onChange={handleContextChange} compact />
              {context.severityPct > 0 && (
                <div style={{ marginTop: '0.8rem' }}>
                  <SeverityMeter severity={{ percentage: context.severityPct, level_en: context.severityLevel, level: context.severityLevel }} compact />
                </div>
              )}
            </div>
          )}

          {/* Context chips */}
          {context.disease !== 'Unknown' && (
            <div style={{ display: 'flex', gap: '0.4rem', marginTop: '0.6rem', flexWrap: 'wrap' }}>
              {[
                ['Disease',  context.disease],
                ['Confidence', `${((context.confidence||0)*100).toFixed(0)}%`],
                context.variety !== 'Unknown'  && ['Variety', context.variety],
                context.season !== 'Unknown'   && ['Season',  context.season],
                context.durationDays > 0       && ['Duration',`${context.durationDays}d`],
                context.affectedPart           && ['Part',    context.affectedPart],
                context.severityPct > 0        && ['Severity',`${context.severityPct}%`],
              ].filter(Boolean).map(([k, v]) => (
                <span key={k} style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', background: 'var(--c-mid)', color: 'var(--c-white)', padding: '0.15rem 0.5rem', border: '1px solid var(--c-accent)' }}>
                  {k}: {v}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '1.5rem', background: 'var(--c-bg)' }}>
        <div style={{ maxWidth: '760px', margin: '0 auto' }}>
          {messages.length === 1 && (
            <div style={{ marginBottom: '1.2rem' }}>
              <div style={{ fontFamily: 'var(--font-ui)', fontSize: '0.58rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--c-mid)', marginBottom: '0.4rem' }}>
                Suggested Questions
              </div>
              <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                {suggestions.map(q => (
                  <button key={q} onClick={() => sendMessage(q)} style={{
                    fontFamily: 'var(--font-body)', fontSize: '0.72rem',
                    padding: '0.35rem 0.7rem', border: '2px solid var(--c-muted)',
                    background: 'var(--c-white)', cursor: 'pointer', transition: 'all 0.1s',
                  }}
                  onMouseEnter={e => { e.target.style.background = 'var(--c-dark)'; e.target.style.color = '#fff' }}
                  onMouseLeave={e => { e.target.style.background = 'var(--c-white)'; e.target.style.color = 'inherit' }}>
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} style={{ marginBottom: '1rem', display: 'flex', flexDirection: msg.role === 'user' ? 'row-reverse' : 'row', gap: '0.7rem', alignItems: 'flex-start' }}>
              <div style={{ width: '2rem', height: '2rem', border: 'var(--border)', background: msg.role === 'user' ? 'var(--c-mid)' : 'var(--c-dark)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.7rem', flexShrink: 0 }}>
                {msg.role === 'user' ? '👤' : '🌿'}
              </div>
              <div style={{ maxWidth: '72%' }}>
                <div style={{
                  background: msg.role === 'user' ? 'var(--c-mid)' : msg.isError ? 'var(--c-error)' : 'var(--c-white)',
                  color: msg.role === 'user' || msg.isError ? 'var(--c-white)' : 'var(--c-dark)',
                  border: 'var(--border)', padding: '0.9rem',
                  boxShadow: msg.role === 'user' ? '3px 3px 0 var(--c-dark)' : '3px 3px 0 var(--c-muted)',
                }}>
                  <p style={{ fontSize: '0.86rem', whiteSpace: 'pre-wrap', lineHeight: 1.7 }}>{msg.content}</p>
                  {msg.voice_url && (
                    <audio controls src={`${BASE_URL}/files/voice/${msg.voice_url.split('/').pop()}`}
                      style={{ marginTop: '0.5rem', width: '100%', height: '30px' }} />
                  )}
                </div>
                <div style={{ display: 'flex', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start', gap: '0.5rem', marginTop: '0.2rem' }}>
                  <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.52rem', color: 'var(--c-muted)' }}>{msg.time}</span>
                  {msg.source && <span style={{ fontFamily: 'var(--font-ui)', fontSize: '0.52rem', color: msg.source === 'groq' ? 'var(--c-success)' : 'var(--c-warn)' }}>via {msg.source}</span>}
                </div>
              </div>
            </div>
          ))}

          {loading && (
            <div style={{ display: 'flex', gap: '0.7rem', alignItems: 'center', marginBottom: '1rem' }}>
              <div style={{ width: '2rem', height: '2rem', border: 'var(--border)', background: 'var(--c-dark)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.7rem' }}>🌿</div>
              <div style={{ background: 'var(--c-white)', border: 'var(--border)', padding: '0.9rem', display: 'flex', gap: '4px', alignItems: 'center' }}>
                {[0,1,2].map(i => <span key={i} style={{ width: '6px', height: '6px', background: 'var(--c-mid)', borderRadius: '50%', display: 'inline-block', animation: `bounce 0.8s ${i*0.2}s infinite` }}></span>)}
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* Input bar */}
      <div style={{ background: 'var(--c-dark)', borderTop: 'var(--border-thick)', borderColor: 'var(--c-mid)', padding: '0.8rem 0', flexShrink: 0 }}>
        <div style={{ maxWidth: '760px', margin: '0 auto', padding: '0 1.5rem', display: 'flex', gap: '0.4rem' }}>
          <input className="input" style={{ background: 'var(--c-bg)', flex: 1 }}
            placeholder={listening ? 'Listening...' : 'Ask about treatment, dosage, timing...'}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
            disabled={loading}
          />
          <button className="btn btn-sm" onClick={startListening}
            style={{ background: listening ? 'var(--c-error)' : 'var(--c-mid)', borderColor: 'var(--c-mid)', padding: '0 0.8rem' }}>
            🎤
          </button>
          <button className="btn btn-sm btn-accent" onClick={() => sendMessage()} disabled={loading || !input.trim()} style={{ padding: '0 1.2rem' }}>
            →
          </button>
        </div>
      </div>

      <style>{`@keyframes bounce{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}`}</style>
    </div>
  )
}

function now() { return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }
