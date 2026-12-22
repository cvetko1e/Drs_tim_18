import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { imageUrl, request } from '../api/client.js'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import Field from '../components/Field.jsx'
import LoadState from '../components/LoadState.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useForm } from '../hooks/useForm.js'
import { useLoad } from '../hooks/useLoad.js'
import {
  DIFFICULTIES,
  SEASONS,
  TAGS,
  TIMES_OF_DAY,
  WATER_TYPES,
  formatDate,
  formatDateTime,
  formatRating,
} from '../labels.js'
import { validateComment } from '../validation.js'

export default function LocationPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const { data: location, error, reload, setData } = useLoad(`/locations/${id}`)

  if (!location) return <LoadState error={error} reload={reload} />

  const isOwner = location.author.id === user.id
  const tags = Object.keys(TAGS).filter((tag) => location[tag])
  return (
    <>
      <h1>{location.name}</h1>
      <p className="muted">
        Autor: {location.author.first_name} {location.author.last_name} · objavljeno{' '}
        {formatDate(location.created_at)}
      </p>
      {isOwner && <OwnerActions location={location} />}
      <img className="hero" src={imageUrl(location.image)} alt={location.name} />

      <section className="card">
        <dl className="facts">
          <Fact label="Tip vode">{WATER_TYPES[location.water_type]}</Fact>
          <Fact label="Ciljna riba">{location.fish.map((fish) => fish.name).join(', ')}</Fact>
          <Fact label="Koordinate">
            {location.latitude}, {location.longitude}
          </Fact>
          <Fact label="Sezona">{SEASONS[location.season]}</Fact>
          <Fact label="Doba dana">{TIMES_OF_DAY[location.time_of_day]}</Fact>
          <Fact label="Trajanje izleta">{location.duration_hours} h</Fact>
          <Fact label="Težina ribolova">{DIFFICULTIES[location.difficulty]}</Fact>
          <Fact label="Broj ribolovaca">{location.recommended_people}</Fact>
          {tags.length > 0 && (
            <Fact label="Oznake">{tags.map((tag) => TAGS[tag]).join(', ')}</Fact>
          )}
        </dl>
        <h2>Oprema i mamci</h2>
        <p className="prewrap">{location.equipment}</p>
        <h2>Koraci i tehnika</h2>
        <p className="prewrap">{location.technique}</p>
      </section>

      <Reactions
        location={location}
        canReact={!isOwner && user.role !== 'admin'}
        onChange={setData}
      />
      <Comments locationId={id} canComment={user.role !== 'admin'} onAdded={reload} />
    </>
  )
}

function Fact({ label, children }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{children}</dd>
    </div>
  )
}

function OwnerActions({ location }) {
  const navigate = useNavigate()
  const [confirming, setConfirming] = useState(false)

  async function remove() {
    await request('DELETE', `/locations/${location.id}`)
    navigate('/', { replace: true })
  }

  return (
    <div className="actions">
      <Link className="button" to={`/lokacije/${location.id}/izmena`}>
        Izmeni
      </Link>
      <button type="button" className="danger" onClick={() => setConfirming(true)}>
        Obriši
      </button>
      {confirming && (
        <ConfirmDialog
          title={`Obrisati lokaciju „${location.name}”?`}
          confirmLabel="Obriši lokaciju"
          onConfirm={remove}
          onClose={() => setConfirming(false)}
        >
          <p>
            Trajno se brišu i njene ocene ({location.rating_count}) i komentari (
            {location.comment_count}), a lokacija nestaje iz omiljenih ({location.favorite_count}).
          </p>
        </ConfirmDialog>
      )}
    </div>
  )
}

function Reactions({ location, canReact, onChange }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function send(method, action, body) {
    setBusy(true)
    setError('')
    try {
      onChange(await request(method, `/locations/${location.id}/${action}`, body))
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="card">
      <h2>Ocena</h2>
      <p>
        {location.average_rating === null
          ? 'Lokacija još nema ocena.'
          : `${formatRating(location.average_rating)} od 5 (broj ocena: ${location.rating_count})`}
      </p>
      {canReact && (
        <>
          <div className="actions" role="group" aria-label="Tvoja ocena">
            <span>Tvoja ocena:</span>
            {[1, 2, 3, 4, 5].map((value) => (
              <button
                key={value}
                type="button"
                className={value === location.my_rating ? '' : 'secondary'}
                aria-pressed={value === location.my_rating}
                disabled={busy}
                onClick={() => send('PUT', 'rating', { value })}
              >
                {value}
              </button>
            ))}
          </div>
          <button
            type="button"
            className="secondary"
            disabled={busy}
            onClick={() => send(location.is_favorite ? 'DELETE' : 'PUT', 'favorite')}
          >
            {location.is_favorite ? 'Ukloni iz omiljenih' : 'Dodaj u omiljene'}
          </button>
        </>
      )}
      {error && <p className="error">{error}</p>}
    </section>
  )
}

const EMPTY_COMMENT = { title: '', text: '' }

function Comments({ locationId, canComment, onAdded }) {
  const { data: comments, error, reload } = useLoad(`/locations/${locationId}/comments`)
  const form = useForm(EMPTY_COMMENT, validateComment)

  async function send(values) {
    await request('POST', `/locations/${locationId}/comments`, values)
    form.setValues(EMPTY_COMMENT)
    reload()
    // Osvežava i broj komentara u podacima o lokaciji.
    onAdded()
  }

  return (
    <section className="card">
      <h2>Komentari {comments && `(${comments.length})`}</h2>
      {canComment && (
        <form onSubmit={form.onSubmit(send)} noValidate>
          <Field form={form} name="title" label="Naslov" />
          <Field form={form} name="text" label="Tekst" multiline />
          {form.message && <p className="error">{form.message}</p>}
          <button type="submit" disabled={form.busy}>
            Objavi komentar
          </button>
        </form>
      )}
      {!comments && <LoadState error={error} reload={reload} />}
      {comments?.length === 0 && <p className="muted">Još nema komentara.</p>}
      <ul className="plain">
        {comments?.map((comment) => (
          <li key={comment.id}>
            <strong>{comment.title}</strong>
            <p className="prewrap">{comment.text}</p>
            <div className="muted small">
              {comment.user.first_name} {comment.user.last_name},{' '}
              {formatDateTime(comment.created_at)}
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
