// src/services/api.js
// All backend API calls with 3-retry exponential backoff.

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function fetchWithRetry(url, options = {}, retries = 3) {
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      const res = await fetch(url, options)
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(err.detail || `HTTP ${res.status}`)
      }
      return await res.json()
    } catch (err) {
      if (attempt === retries) throw err
      await new Promise(r => setTimeout(r, 500 * Math.pow(2, attempt - 1)))
    }
  }
}

// ── Auth ──────────────────────────────────────────────────────────────────────
export async function googleAuth(idToken, name = '') {
  return fetchWithRetry(`${BASE_URL}/auth/google`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ id_token: idToken, name }),
  })
}

export async function registerFarmer(data) {
  return fetchWithRetry(`${BASE_URL}/register`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify(data),
  })
}

// ── Core ──────────────────────────────────────────────────────────────────────
export async function healthCheck() {
  return fetchWithRetry(`${BASE_URL}/health`)
}

export async function predictDisease({
  file, farmerId, district, language = 'en',
  generateVoice = false, durationDays = 0,
  affectedPart = 'Unknown', runSeverity = true,
}) {
  const form = new FormData()
  form.append('file',           file)
  form.append('farmer_id',      farmerId)
  form.append('language',       language)
  form.append('generate_voice', String(generateVoice))
  form.append('duration_days',  String(durationDays))
  form.append('affected_part',  affectedPart)
  form.append('run_severity',   String(runSeverity))
  if (district) form.append('district', district)
  return fetchWithRetry(`${BASE_URL}/predict`, { method: 'POST', body: form })
}

export async function severityOnly(file, disease = 'Unknown') {
  const form = new FormData()
  form.append('file',    file)
  form.append('disease', disease)
  return fetchWithRetry(`${BASE_URL}/severity`, { method: 'POST', body: form })
}

export async function chatWithAgent({
  question, disease, confidence, variety, season, language,
  generateVoice = false, durationDays = 0, affectedPart = 'Unknown',
  district = 'Unknown', severityPct = 0, severityLevel = 'unknown',
}) {
  return fetchWithRetry(`${BASE_URL}/chat`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({
      question, disease, confidence, variety, season, language,
      generate_voice:  generateVoice,
      duration_days:   durationDays,
      affected_part:   affectedPart,
      district,
      severity_pct:    severityPct,
      severity_level:  severityLevel,
    }),
  })
}

export async function getFarmerHistory(farmerId, limit = 20) {
  return fetchWithRetry(`${BASE_URL}/history/${encodeURIComponent(farmerId)}?limit=${limit}`)
}

export async function getFarmerProfile(farmerId) {
  return fetchWithRetry(`${BASE_URL}/farmer/${encodeURIComponent(farmerId)}`)
}

export async function submitFeedback({ diagnosisId, farmerId, correctedLabel, comments = '' }) {
  return fetchWithRetry(`${BASE_URL}/feedback`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({
      diagnosis_id:    diagnosisId,
      farmer_id:       farmerId,
      corrected_label: correctedLabel,
      comments,
    }),
  })
}

export async function getLanguages() {
  return fetchWithRetry(`${BASE_URL}/languages`)
}

export async function generateVoice(text, language) {
  const form = new FormData()
  form.append('text',     text)
  form.append('language', language)
  return fetchWithRetry(`${BASE_URL}/voice`, { method: 'POST', body: form })
}
