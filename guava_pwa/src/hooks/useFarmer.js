// src/hooks/useFarmer.js
// Global farmer session management using localStorage

import { useState, useEffect, createContext, useContext } from 'react'

const FarmerContext = createContext(null)

export function FarmerProvider({ children }) {
  const [farmer, setFarmerState] = useState(() => {
    try {
      const stored = localStorage.getItem('guavamd_farmer')
      return stored ? JSON.parse(stored) : null
    } catch { return null }
  })

  const setFarmer = (data) => {
    setFarmerState(data)
    if (data) localStorage.setItem('guavamd_farmer', JSON.stringify(data))
    else localStorage.removeItem('guavamd_farmer')
  }

  const logout = () => setFarmer(null)

  const updateFarmer = (updates) => {
    const updated = { ...farmer, ...updates }
    setFarmer(updated)
  }

  return (
    <FarmerContext.Provider value={{ farmer, setFarmer, logout, updateFarmer }}>
      {children}
    </FarmerContext.Provider>
  )
}

export function useFarmer() {
  const ctx = useContext(FarmerContext)
  if (!ctx) throw new Error('useFarmer must be used within FarmerProvider')
  return ctx
}
