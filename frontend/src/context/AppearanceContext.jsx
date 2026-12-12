import { createContext, useContext, useEffect, useState } from 'react'

const AppearanceContext = createContext(null)
const OPTIONS = ['day', 'night', 'system']

function readPreference(key) {
  try {
    const value = localStorage.getItem(key)
    return OPTIONS.includes(value) ? value : 'system'
  } catch {
    return 'system'
  }
}

// Mounted with a user-specific key: account switches cannot reuse another preference.
export function AppearanceProvider({ storageKey, children }) {
  const [preference, setPreference] = useState(() => readPreference(storageKey))
  const [systemDark, setSystemDark] = useState(() => window.matchMedia('(prefers-color-scheme: dark)').matches)

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const update = () => setSystemDark(media.matches)
    update()
    media.addEventListener('change', update)
    const sync = (event) => {
      if (event.key === storageKey || event.key === null) setPreference(readPreference(storageKey))
    }
    window.addEventListener('storage', sync)
    return () => {
      media.removeEventListener('change', update)
      window.removeEventListener('storage', sync)
    }
  }, [storageKey])

  function choose(value) {
    if (!OPTIONS.includes(value)) return
    setPreference(value)
    try {
      localStorage.setItem(storageKey, value)
    } catch {
      // The current session remains usable when browser storage is unavailable.
    }
  }

  const theme = preference === 'system' ? (systemDark ? 'night' : 'day') : preference
  return <AppearanceContext.Provider value={{ preference, theme, choose }}>{children}</AppearanceContext.Provider>
}

export function useAppearance() {
  return useContext(AppearanceContext)
}
