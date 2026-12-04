import { useCallback, useEffect, useState } from 'react'
import { ENGINE_URL, fetchReadiness } from '../api/engine.js'

const SERVICE_NAMES = {
  postgres: 'PostgreSQL',
  redis: 'Redis',
}

export default function HomePage() {
  const [result, setResult] = useState(null) // null = učitavanje

  const check = useCallback(async () => {
    setResult(null)
    setResult(await fetchReadiness())
  }, [])

  useEffect(() => {
    let active = true
    fetchReadiness().then((value) => {
      if (active) setResult(value)
    })
    return () => {
      active = false
    }
  }, [])

  return (
    <main className="page">
      <h1>Platforma za razmenu ribolovnih lokacija i ulova</h1>
      <p className="subtitle">Distribuirani računarski sistemi · Tim 18</p>

      <section className="card">
        <h2>Stanje sistema</h2>
        <p className="muted">
          Engine: <code>{ENGINE_URL || 'nije podešen'}</code>
        </p>
        <Status result={result} />
        <button type="button" onClick={check} disabled={result === null}>
          Proveri ponovo
        </button>
      </section>
    </main>
  )
}

function Status({ result }) {
  if (result === null) {
    return <p className="status loading">Proveravam Engine…</p>
  }

  switch (result.kind) {
    case 'ready':
      return (
        <>
          <p className="status ok">Sistem je spreman.</p>
          <ServiceList services={result.services} />
        </>
      )
    case 'not_ready':
      return (
        <>
          <p className="status warn">Engine radi, ali neka zavisnost nije dostupna.</p>
          <ServiceList services={result.services} />
        </>
      )
    case 'engine_unreachable':
      return (
        <p className="status error">
          Engine nije dostupan. Proveri da li je pokrenut, da li je VITE_ENGINE_URL
          ispravan i da li Engine dozvoljava ovaj origin (CLIENT_ORIGIN).
        </p>
      )
    case 'not_configured':
      return (
        <p className="status error">
          VITE_ENGINE_URL nije postavljen. Kopiraj client/.env.example u client/.env i
          restartuj Vite.
        </p>
      )
    default:
      return (
        <p className="status error">Engine je vratio neočekivan odgovor (HTTP {result.status}).</p>
      )
  }
}

function ServiceList({ services }) {
  return (
    <ul className="services">
      {Object.entries(services).map(([name, state]) => (
        <li key={name}>
          <span>{SERVICE_NAMES[name] ?? name}</span>
          <span className={state === 'ok' ? 'ok' : 'error'}>
            {state === 'ok' ? 'dostupan' : 'nedostupan'}
          </span>
        </li>
      ))}
    </ul>
  )
}
