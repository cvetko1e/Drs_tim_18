import { useEffect, useState } from 'react'
import { imageUrl, request } from '../api/client.js'
import Field from '../components/Field.jsx'
import LoadState from '../components/LoadState.jsx'
import PersonFields from '../components/PersonFields.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useForm } from '../hooks/useForm.js'
import { useLoad } from '../hooks/useLoad.js'
import { REQUEST_STATUSES, ROLES, formatDate, formatDateTime } from '../labels.js'
import { validateImage, validatePasswordChange, validateProfile } from '../validation.js'

export default function ProfilePage() {
  const { user } = useAuth()
  return (
    <>
      <h1>
        {user.first_name} {user.last_name}
      </h1>
      <p className="muted">
        {ROLES[user.role]} · na platformi od {formatDate(user.created_at)}
      </p>
      <ProfileImage />
      {user.role !== 'admin' && <AuthorRequest />}
      <PersonalData />
      <PasswordChange />
    </>
  )
}

function ProfileImage() {
  const { user, setUser } = useAuth()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function upload(event) {
    const input = event.target
    const file = input.files[0]
    if (!file) return
    const problem = validateImage(file)
    setError(problem ?? '')
    if (!problem) {
      const body = new FormData()
      body.append('image', file)
      setBusy(true)
      try {
        setUser(await request('PUT', '/users/me/image', body))
      } catch (failure) {
        setError(failure.fields.image ?? failure.message)
      } finally {
        setBusy(false)
      }
    }
    // Omogućava da se isti fajl izabere ponovo.
    input.value = ''
  }

  return (
    <section className="card">
      <h2>Slika profila</h2>
      {user.image ? (
        <img className="avatar" src={imageUrl(user.image)} alt="Slika profila" />
      ) : (
        <p className="muted">Slika još nije dodata.</p>
      )}
      <div className="field">
        <label htmlFor="profile-image">{user.image ? 'Zameni sliku' : 'Dodaj sliku'}</label>
        <input
          id="profile-image"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={upload}
          disabled={busy}
        />
        {error && <span className="error small">{error}</span>}
      </div>
    </section>
  )
}

function AuthorRequest() {
  const { user } = useAuth()
  const { data: requests, error, reload } = useLoad('/users/me/role-requests')
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)

  // Odluka administratora menja ulogu, pa se tada učitava i novo stanje zahteva.
  useEffect(() => {
    reload()
  }, [user, reload])

  async function send() {
    setBusy(true)
    setProblem('')
    try {
      await request('POST', '/users/me/role-requests')
      reload()
    } catch (failure) {
      setProblem(failure.message)
    } finally {
      setBusy(false)
    }
  }

  const pending = requests?.some((item) => item.status === 'pending')
  return (
    <section className="card">
      <h2>Uloga autora</h2>
      {user.role === 'autor' ? (
        <p className="ok">Tvoj nalog ima ulogu autora i možeš da objavljuješ lokacije.</p>
      ) : (
        <p>Samo autori objavljuju lokacije. Zahtev odobrava administrator.</p>
      )}
      {!requests && <LoadState error={error} reload={reload} />}
      {requests?.length > 0 && (
        <ul className="plain">
          {requests.map((item) => (
            <li key={item.id}>
              <strong>{REQUEST_STATUSES[item.status]}</strong>, poslat{' '}
              {formatDateTime(item.created_at)}
              {item.rejection_reason && (
                <p className="prewrap">Razlog odbijanja: {item.rejection_reason}</p>
              )}
            </li>
          ))}
        </ul>
      )}
      {problem && <p className="error">{problem}</p>}
      {requests && !pending && user.role === 'ribolovac' && (
        <button type="button" onClick={send} disabled={busy}>
          Pošalji zahtev
        </button>
      )}
    </section>
  )
}

function PersonalData() {
  const { user, setUser } = useAuth()
  const form = useForm(user, validateProfile)
  const [saved, setSaved] = useState(false)

  async function save(values) {
    setSaved(false)
    const updated = await request('PUT', '/users/me', values)
    setUser(updated)
    form.setValues(updated)
    setSaved(true)
  }

  return (
    <section className="card">
      <h2>Lični podaci</h2>
      <form onSubmit={form.onSubmit(save)} onChange={() => setSaved(false)} noValidate>
        <PersonFields form={form} />
        {form.message && <p className="error">{form.message}</p>}
        {saved && <p className="ok">Podaci su sačuvani.</p>}
        <button type="submit" disabled={form.busy}>
          Sačuvaj podatke
        </button>
      </form>
    </section>
  )
}

const EMPTY_PASSWORDS = { current_password: '', new_password: '' }

function PasswordChange() {
  const form = useForm(EMPTY_PASSWORDS, validatePasswordChange)
  const [saved, setSaved] = useState(false)

  async function save(values) {
    setSaved(false)
    await request('PUT', '/users/me/password', values)
    form.setValues(EMPTY_PASSWORDS)
    setSaved(true)
  }

  return (
    <section className="card">
      <h2>Promena lozinke</h2>
      <form onSubmit={form.onSubmit(save)} noValidate>
        <div className="row">
          <Field
            form={form}
            name="current_password"
            label="Trenutna lozinka"
            type="password"
            autoComplete="current-password"
          />
          <Field
            form={form}
            name="new_password"
            label="Nova lozinka"
            type="password"
            autoComplete="new-password"
          />
        </div>
        {form.message && <p className="error">{form.message}</p>}
        {saved && <p className="ok">Lozinka je promenjena.</p>}
        <button type="submit" disabled={form.busy}>
          Promeni lozinku
        </button>
      </form>
    </section>
  )
}
