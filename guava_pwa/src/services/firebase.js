// src/services/firebase.js
// Firebase Google Auth integration.
//
// ── SETUP STEPS ──────────────────────────────────────────────────────────────
// 1. Go to console.firebase.google.com
// 2. Create project "GuavaMD" → Authentication → Sign-in method → Enable Google
// 3. Project Settings → Web App → Copy the firebaseConfig object
// 4. Paste the values into your .env file:
//
//    VITE_FIREBASE_API_KEY=AIza...
//    VITE_FIREBASE_AUTH_DOMAIN=guavamd.firebaseapp.com
//    VITE_FIREBASE_PROJECT_ID=guavamd-xxxxx
//    VITE_FIREBASE_APP_ID=1:xxx:web:xxx
//
// 5. Run: npm install firebase
// 6. Google Sign-In will automatically become active.
// ─────────────────────────────────────────────────────────────────────────────

const FIREBASE_CONFIG = {
  apiKey:     import.meta.env.VITE_FIREBASE_API_KEY     || '',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || '',
  projectId:  import.meta.env.VITE_FIREBASE_PROJECT_ID  || '',
  appId:      import.meta.env.VITE_FIREBASE_APP_ID      || '',
}

/**
 * Returns true if Firebase env vars have been configured.
 */
export function isFirebaseConfigured() {
  return !!(FIREBASE_CONFIG.apiKey && FIREBASE_CONFIG.authDomain)
}

/**
 * Trigger Google Sign-In popup.
 * Returns { idToken, displayName, email }
 * Throws if Firebase is not configured or sign-in fails.
 */
export async function signInWithGoogle() {
  if (!isFirebaseConfigured()) {
    throw new Error('Firebase is not configured. Add VITE_FIREBASE_* keys to .env file.')
  }

  // Dynamic import so the app doesn't crash if 'firebase' isn't installed yet
  try {
    const { initializeApp, getApps } = await import('firebase/app')
    const { getAuth, signInWithPopup, GoogleAuthProvider } = await import('firebase/auth')

    // Initialize only once
    const firebaseApp = getApps().length === 0
      ? initializeApp(FIREBASE_CONFIG)
      : getApps()[0]

    const auth     = getAuth(firebaseApp)
    const provider = new GoogleAuthProvider()
    provider.addScope('profile')
    provider.addScope('email')

    const result      = await signInWithPopup(auth, provider)
    const idToken     = await result.user.getIdToken()
    const displayName = result.user.displayName || result.user.email?.split('@')[0] || 'Farmer'
    const email       = result.user.email || ''

    return { idToken, displayName, email }

  } catch (err) {
    if (err.code === 'auth/popup-closed-by-user') {
      throw new Error('Sign-in cancelled.')
    }
    if (err.message?.includes("Cannot find module")) {
      throw new Error("Firebase SDK not installed. Run: npm install firebase")
    }
    throw new Error(err.message || 'Google sign-in failed.')
  }
}

/**
 * Sign out current Firebase user.
 */
export async function signOutGoogle() {
  if (!isFirebaseConfigured()) return
  try {
    const { getApps } = await import('firebase/app')
    const { getAuth, signOut } = await import('firebase/auth')
    if (getApps().length > 0) {
      await signOut(getAuth(getApps()[0]))
    }
  } catch { /* silent */ }
}
