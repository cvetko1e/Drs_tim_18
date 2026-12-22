import { useEffect, useState } from 'react'
import { io } from 'socket.io-client'
import { getToken, request } from '../api/client.js'
import { ENGINE_URL } from '../api/engine.js'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import Field from '../components/Field.jsx'
import LoadState from '../components/LoadState.jsx'
import { useForm } from '../hooks/useForm.js'
import { useLoad } from '../hooks/useLoad.js'
import { ROLES, formatDate, formatDateTime } from '../labels.js'
import { validateRejection } from '../validation.js'

export default function AdminPage() {
  const users = useLoad('/admin/users')
  return (
    <>
      <h1>Administracija</h1>
      <RoleRequests onDecided={users.reload} />
      <Users {...users} />
    </>
  )
}

function RoleRequests({ onDecided }) {
  const { data: requests, error, reload } = useLoad('/admin/role-requests')
  const [live, setLive] = useState(false)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    const socket = io(ENGINE_URL, { auth: { token: getToken() } })
    // Posle prekida veze lista se učitava ponovo, da se ništa ne propusti.
    socket.on('connect', () => {
      setLive(true)
      reload()
    })
    socket.on('disconnect', () => setLive(false))
    socket.on('author_request.created', reload)
    return () => socket.disconnect()
  }, [reload])

  function decided(result) {
    const outcome = result.status === 'approved' ? 'odobren' : 'odbijen'
    const email = result.email_queued
      ? 'Imejl je predat na slanje.'
      : 'Imejl nije poslat jer SMTP nije podešen u engine/.env.'
    setNotice(`Zahtev korisnika ${result.user.email} je ${outcome}. ${email}`)
    reload()
    onDecided()
  }

  return (
    <section className="card">
      <h2>Zahtevi za ulogu autora</h2>
      <p className={live ? 'ok small' : 'muted small'}>
        {live ? 'Novi zahtevi stižu uživo.' : 'Povezivanje za prikaz uživo…'}
      </p>
      {notice && <p role="status">{notice}</p>}
      {!requests && <LoadState error={error} reload={reload} />}
      {requests?.length === 0 && <p className="muted">Nema zahteva koji čekaju odluku.</p>}
      <ul className="plain">
        {requests?.map((item) => (
          <RoleRequest key={item.id} item={item} onDecided={decided} onStale={reload} />
        ))}
      </ul>
    </section>
  )
}

function RoleRequest({ item, onDecided, onStale }) {
  const [rejecting, setRejecting] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const form = useForm({ reason: '' }, validateRejection)

  async function approve() {
    setBusy(true)
    setError('')
    try {
      onDecided(await request('POST', `/admin/role-requests/${item.id}/approve`))
    } catch (failure) {
      setError(failure.message)
      setBusy(false)
      // Drugi administrator je u međuvremenu odlučio.
      if (failure.code === 'already_decided') onStale()
    }
  }

  async function reject(values) {
    onDecided(await request('POST', `/admin/role-requests/${item.id}/reject`, values))
  }

  return (
    <li>
      <strong>
        {item.user.first_name} {item.user.last_name}
      </strong>{' '}
      ({item.user.email})
      <div className="muted small">Poslat {formatDateTime(item.created_at)}</div>
      {error && <p className="error">{error}</p>}
      {rejecting ? (
        <form onSubmit={form.onSubmit(reject)} noValidate>
          <Field
            form={form}
            id={`reason-${item.id}`}
            name="reason"
            label="Razlog odbijanja"
            multiline
          />
          {form.message && <p className="error">{form.message}</p>}
          <div className="actions">
            <button type="submit" className="danger" disabled={form.busy}>
              Odbij zahtev
            </button>
            <button type="button" className="secondary" onClick={() => setRejecting(false)}>
              Odustani
            </button>
          </div>
        </form>
      ) : (
        <div className="actions">
          <button type="button" onClick={approve} disabled={busy}>
            Odobri
          </button>
          <button type="button" className="secondary" onClick={() => setRejecting(true)}>
            Odbij…
          </button>
        </div>
      )}
    </li>
  )
}

function Users({ data: users, error, reload }) {
  const [selected, setSelected] = useState(null)

  return (
    <section className="card">
      <h2>Korisnici {users && `(${users.length})`}</h2>
      {!users && <LoadState error={error} reload={reload} />}
      {users && (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Ime i prezime</th>
                <th>Email</th>
                <th>Uloga</th>
                <th>Pridružen</th>
                <th aria-label="Radnje" />
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr key={user.id}>
                  <td>
                    {user.first_name} {user.last_name}
                  </td>
                  <td>{user.email}</td>
                  <td>{ROLES[user.role]}</td>
                  <td>{formatDate(user.created_at)}</td>
                  <td>
                    {user.role !== 'admin' && (
                      <button
                        type="button"
                        className="danger"
                        aria-label={`Obriši nalog ${user.email}`}
                        onClick={() => setSelected(user)}
                      >
                        Obriši
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {selected && (
        <DeleteUser user={selected} onClose={() => setSelected(null)} onDeleted={reload} />
      )}
    </section>
  )
}

function DeleteUser({ user, onClose, onDeleted }) {
  const { data, error } = useLoad(`/admin/users/${user.id}/deletion-preview`)

  async function remove() {
    await request('DELETE', `/admin/users/${user.id}`)
    onDeleted()
    onClose()
  }

  return (
    <ConfirmDialog
      title={`Obrisati nalog ${user.email}?`}
      confirmLabel="Obriši nalog"
      onConfirm={remove}
      onClose={onClose}
    >
      {error && <p className="error">{error.message}</p>}
      {data && (
        <p>
          Trajno se brišu i lokacije ({data.locations}), ocene ({data.ratings}), omiljene (
          {data.favorites}) i komentari ({data.comments}) ovog korisnika. Sa lokacijama nestaju i
          tuđe ocene i komentari na njima.
        </p>
      )}
    </ConfirmDialog>
  )
}
