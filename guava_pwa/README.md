# GuavaMD – Phase 4 PWA

Progressive Web App for guava disease detection. Connects to the Phase 3 FastAPI backend.

---

## Tech Stack
- React 18 + React Router v6
- Vite + vite-plugin-pwa
- Brutalist design (Audiowide font, purple palette, no gradients)
- Web Speech API for voice input
- gTTS audio playback for voice responses

---

## Prerequisites

- Node.js 18+ installed (https://nodejs.org)
- Phase 3 backend running on `http://localhost:8000`
- Your `.env` file has `VITE_API_URL=http://localhost:8000`

---

## Folder Structure

```
guava_pwa/
├── public/
│   ├── manifest.json         ← PWA manifest
│   ├── offline.html          ← Offline fallback page
│   └── icons/
│       ├── favicon.svg
│       ├── icon-192.png
│       └── icon-512.png
├── src/
│   ├── components/
│   │   ├── Navbar.jsx        ← Top navigation (desktop)
│   │   └── BottomNav.jsx     ← Bottom navigation (mobile)
│   ├── hooks/
│   │   ├── useFarmer.js      ← Farmer session context
│   │   └── useToast.js       ← Toast notification hook
│   ├── pages/
│   │   ├── Login.jsx         ← Farmer ID login
│   │   ├── AccountSetup.jsx  ← District + language setup
│   │   ├── Home.jsx          ← Rich homepage with content sections
│   │   ├── Scan.jsx          ← Image upload + disease detection
│   │   ├── Chat.jsx          ← AI conversational agent
│   │   ├── History.jsx       ← Past diagnoses
│   │   └── Profile.jsx       ← Farmer profile + language settings
│   ├── services/
│   │   └── api.js            ← All backend API calls with retry logic
│   ├── App.jsx               ← Routing + protected routes
│   ├── main.jsx              ← React entry point
│   └── index.css             ← Full design system (CSS variables)
├── .env                      ← API URL config
├── index.html
├── package.json
└── vite.config.js
```

---

## Setup & Run

### Step 1 — Place this folder
Put `guava_pwa/` inside your project root:
```
D:\machine learning project\
├── guava_backend\     ← Phase 3 backend
└── guava_pwa\         ← Phase 4 frontend (this folder)
```

### Step 2 — Install dependencies
```powershell
cd "D:\machine learning project\guava_pwa"
npm install
```

### Step 3 — Set environment variable
Edit `.env`:
```
VITE_API_URL=http://localhost:8000
```

### Step 4 — Start the backend (in Terminal 1)
```powershell
cd "D:\machine learning project\guava_backend"
venv\Scripts\activate
python run.py
```

### Step 5 — Start the frontend (in Terminal 2)
```powershell
cd "D:\machine learning project\guava_pwa"
npm run dev
```

Open: **http://localhost:5173**

---

## Using the App

1. **Login** — Enter your name and a Farmer ID (e.g. `FARMER_001`)
2. **Setup** — Select your district and preferred language
3. **Home** — Browse information about the system
4. **Scan** — Upload a guava leaf/fruit photo → get instant AI diagnosis
5. **Chat** — Ask follow-up questions to the Groq AI agent
6. **History** — View all past diagnoses
7. **Profile** — Update district, language, farm details

---

## Languages Supported

| Code | Language   |
|------|-----------|
| en   | English    |
| hi   | हिन्दी     |
| mr   | मराठी      |
| bn   | বাংলা      |
| ta   | தமிழ்      |
| ml   | മലയാളം     |

---

## Voice Features

- **Voice Input (STT)**: Uses browser Web Speech API — works in Chrome/Edge on Android
- **Voice Output (TTS)**: Toggle "Voice On" in Chat → audio plays via gTTS files from backend
- **Language-aware**: Both STT and TTS respect your selected language

---

## PWA Installation (Android)

1. Open `http://localhost:5173` in Chrome on Android
2. Tap the three-dot menu → "Add to Home Screen"
3. App installs like a native app

For iOS: Safari → Share → Add to Home Screen

---

## Production Build

```powershell
npm run build
```
Output goes to `dist/`. Deploy `dist/` to any static host (Netlify, Vercel, nginx).

### Deploy on Netlify
1. `npm run build`
2. Drag `dist/` folder to netlify.com/drop
3. Update `VITE_API_URL` to your backend's public URL

---

## Backend Endpoints Used

| Endpoint            | Used In      |
|--------------------|-------------|
| GET  /health        | Login page   |
| POST /predict       | Scan page    |
| POST /chat          | Chat page    |
| POST /voice         | Chat page    |
| GET  /history/{id}  | History page |
| POST /feedback      | History page |
| GET  /languages     | Setup page   |
| GET  /files/voice/* | Audio playback|

---

## Troubleshooting

**CORS error** — Make sure `python run.py` is running and CORS is enabled in backend (`allow_origins=["*"]`)

**Models not loading** — Verify ONNX files are in `guava_backend/models/`

**Chat not responding** — Check `GROQ_API_KEY` is set in `guava_backend/.env`

**Voice not working** — Must use Chrome or Edge browser; Safari has limited STT support

---

## Phase 5 (Upcoming)
- Mask R-CNN infection severity % detection
- Neighbour farm disease alerts
- Offline ML with ONNX.js (browser inference)
