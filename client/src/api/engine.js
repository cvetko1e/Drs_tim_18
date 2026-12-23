// Jedino mesto gde klijent zna adresu Engine-a. Vrednost dolazi iz
// VITE_ENGINE_URL (client/.env), nikad nije upisana u kod.
export const ENGINE_URL = (import.meta.env.VITE_ENGINE_URL ?? '').replace(/\/+$/, '')

const TIMEOUT_MS = 5000

/**
 * Poziva GET /api/ready i vraća jedno od stanja:
 *   { kind: 'ready', services }        -> HTTP 200
 *   { kind: 'not_ready', services }    -> HTTP 503, neka zavisnost ne radi
 *   { kind: 'engine_unreachable' }     -> Engine se ne javlja (mreža, timeout, CORS)
 *   { kind: 'unexpected', status }     -> Engine je odgovorio nečim neočekivanim
 *   { kind: 'not_configured' }         -> VITE_ENGINE_URL nije postavljen
 */
export async function fetchReadiness() {
  if (!ENGINE_URL) {
    return { kind: 'not_configured' }
  }

  let response
  try {
    response = await fetch(`${ENGINE_URL}/api/ready`, {
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    return { kind: 'engine_unreachable' }
  }

  if (response.status !== 200 && response.status !== 503) {
    return { kind: 'unexpected', status: response.status }
  }

  try {
    const body = await response.json()
    return {
      kind: response.status === 200 ? 'ready' : 'not_ready',
      services: body.services ?? {},
    }
  } catch {
    return { kind: 'unexpected', status: response.status }
  }
}
