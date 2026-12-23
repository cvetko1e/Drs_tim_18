import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { clearToken, getToken, request, setToken, setUnauthorizedHandler } from '../api/client.js'

const AuthContext = createContext(null)

export const useAuth = () => useContext(AuthContext)

/** Prijavljeni korisnik. Uloga stiže od Engine-a, koji je svejedno proverava. */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // Posle osvežavanja stranice token postoji, ali korisnika tek treba učitati.
  const [loading, setLoading] = useState(() => Boolean(getToken()))
  const [error, setError] = useState(null)

  const refresh = useCallback(async () => {
    if (!getToken()) return
    try {
      setUser(await request('GET', '/users/me'))
      setError(null)
    } catch (failure) {
      setError(failure)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearToken()
      setUser(null)
    })
    refresh()
    // Povratak na karticu učitava korisnika ponovo, pa se odobrena uloga autora
    // vidi bez nove prijave.
    window.addEventListener('focus', refresh)
    return () => window.removeEventListener('focus', refresh)
  }, [refresh])

  async function login(credentials) {
    const data = await request('POST', '/auth/login', credentials)
    setToken(data.access_token)
    setError(null)
    setUser(data.user)
  }

  async function logout() {
    try {
      await request('POST', '/auth/logout')
    } catch {
      // Token se briše iz pregledača i kada Engine nije dostupan.
    }
    clearToken()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, error, login, logout, refresh, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}
