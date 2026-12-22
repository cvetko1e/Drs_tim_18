/** Prikaz dok podaci nisu stigli: učitavanje ili greška sa novim pokušajem. */
export default function LoadState({ error, reload }) {
  if (!error) return <p className="muted">Učitavanje…</p>
  return (
    <div>
      <p className="error">{error.message}</p>
      <button type="button" onClick={reload}>
        Pokušaj ponovo
      </button>
    </div>
  )
}
