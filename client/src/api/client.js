import { ENGINE_URL } from './engine.js'

// sessionStorage: svaka kartica ima svoju prijavu i ona nestaje kad se zatvori.
const TOKEN_KEY = 'ribolov.token'

export const getToken = () => sessionStorage.getItem(TOKEN_KEY)
export const setToken = (token) => sessionStorage.setItem(TOKEN_KEY, token)
export const clearToken = () => sessionStorage.removeItem(TOKEN_KEY)

let onUnauthorized = () => {}
/** AuthContext ovde prijavljuje šta se radi kada token više ne važi. */
export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler
}

export class ApiError extends Error {
  constructor(status, body) {
    super(body.message ?? 'Došlo je do greške. Pokušaj ponovo.')
    this.status = status
    this.code = body.error
    this.fields = body.fields ?? {}
  }
}

/** Šalje zahtev Engine-u. `body` je običan objekat (JSON) ili FormData. */
export async function request(method, path, body) {
  const token = getToken()
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  const isForm = body instanceof FormData
  if (body && !isForm) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(`${ENGINE_URL}/api${path}`, {
      method,
      headers,
      body: isForm || !body ? body : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, { error: 'network', message: 'Engine nije dostupan. Pokušaj ponovo.' })
  }

  if (response.status === 204) return null
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    // Token je u međuvremenu mogao biti zamenjen novom prijavom.
    if (data.error === 'unauthorized' && token === getToken()) onUnauthorized()
    throw new ApiError(response.status, data)
  }
  return data
}

export const imageUrl = (name) => `${ENGINE_URL}/api/images/${name}`
