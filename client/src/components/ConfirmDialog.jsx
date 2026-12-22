import { useEffect, useRef, useState } from 'react'

/** Potvrda pre brisanja. `onConfirm` briše; greška se prikazuje u dijalogu. */
export default function ConfirmDialog({ title, children, confirmLabel, onConfirm, onClose }) {
  const dialog = useRef(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    dialog.current.showModal()
  }, [])

  async function confirm() {
    setBusy(true)
    setError('')
    try {
      await onConfirm()
    } catch (failure) {
      setError(failure.message)
      setBusy(false)
    }
  }

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="dialog-title">
      <h2 id="dialog-title">{title}</h2>
      {children}
      {error && <p className="error">{error}</p>}
      <div className="actions">
        <button type="button" className="danger" onClick={confirm} disabled={busy}>
          {confirmLabel}
        </button>
        <button type="button" className="secondary" onClick={onClose} disabled={busy}>
          Odustani
        </button>
      </div>
    </dialog>
  )
}
