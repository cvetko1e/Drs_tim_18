import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { imageUrl, request } from '../api/client.js'
import Field, { FieldError } from '../components/Field.jsx'
import LoadState from '../components/LoadState.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useForm } from '../hooks/useForm.js'
import { useLoad } from '../hooks/useLoad.js'
import { DIFFICULTIES, SEASONS, TAGS, TIMES_OF_DAY, WATER_TYPES } from '../labels.js'
import { validateImage, validateLocation } from '../validation.js'

const EMPTY = {
  name: '',
  latitude: '',
  longitude: '',
  water_type: '',
  season: '',
  time_of_day: '',
  duration_hours: '',
  difficulty: '',
  recommended_people: '',
  equipment: '',
  technique: '',
  fish_ids: [],
  night_fishing: false,
  free_access: false,
  kid_friendly: false,
  permit_required: false,
}

const NUMBERS = ['latitude', 'longitude', 'duration_hours', 'recommended_people']

export function NewLocationPage() {
  return <LocationForm title="Nova lokacija" initial={EMPTY} />
}

export function EditLocationPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const { data, error, reload } = useLoad(`/locations/${id}`)
  if (!data) return <LoadState error={error} reload={reload} />
  if (data.author.id !== user.id) {
    return <p className="error">Samo autor lokacije može da je menja.</p>
  }
  const initial = { ...data, fish_ids: data.fish.map((fish) => fish.id) }
  return <LocationForm title="Izmena lokacije" initial={initial} location={data} />
}

function LocationForm({ title, initial, location }) {
  const navigate = useNavigate()
  const species = useLoad('/fish-species')
  const [image, setImage] = useState(null)

  const form = useForm(initial, (values) => {
    const errors = validateLocation(values)
    // Pri izmeni ostaje postojeća slika ako nova nije izabrana.
    const problem = validateImage(image, !location)
    if (problem) errors.image = problem
    return errors
  })

  async function save(values) {
    const data = Object.fromEntries(Object.keys(EMPTY).map((key) => [key, values[key]]))
    for (const field of NUMBERS) data[field] = Number(data[field])
    const body = new FormData()
    body.append('data', JSON.stringify(data))
    if (image) body.append('image', image)

    const saved = location
      ? await request('PUT', `/locations/${location.id}`, body)
      : await request('POST', '/locations', body)
    navigate(`/lokacije/${saved.id}`)
  }

  function toggleFish(id) {
    const selected = form.values.fish_ids
    form.setValue(
      'fish_ids',
      selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id],
    )
  }

  return (
    <section className="card">
      <h1>{title}</h1>
      <form onSubmit={form.onSubmit(save)} noValidate>
        <Field
          form={form}
          name="name"
          label="Naziv lokacije"
          placeholder="npr. Dunav kod Banatske Palanke"
        />
        <div className="row">
          <Field
            form={form}
            name="latitude"
            label="Geografska širina"
            type="number"
            step="any"
            hint="Od −90 do 90."
          />
          <Field
            form={form}
            name="longitude"
            label="Geografska dužina"
            type="number"
            step="any"
            hint="Od −180 do 180."
          />
        </div>
        <div className="row">
          <Field form={form} name="water_type" label="Tip vode" options={WATER_TYPES} />
          <Field form={form} name="difficulty" label="Težina ribolova" options={DIFFICULTIES} />
        </div>

        <fieldset aria-describedby={form.errors.fish_ids ? 'fish_ids-error' : undefined}>
          <legend>Ciljna riba (jedna ili više vrsta)</legend>
          {!species.data && <LoadState error={species.error} reload={species.reload} />}
          <div className="checks">
            {species.data?.map((fish) => (
              <label key={fish.id}>
                <input
                  type="checkbox"
                  name="fish_ids"
                  checked={form.values.fish_ids.includes(fish.id)}
                  onChange={() => toggleFish(fish.id)}
                />
                {fish.name}
              </label>
            ))}
          </div>
          <FieldError name="fish_ids" error={form.errors.fish_ids} />
        </fieldset>

        <div className="row">
          <Field form={form} name="season" label="Preporučena sezona" options={SEASONS} />
          <Field
            form={form}
            name="time_of_day"
            label="Preporučeno doba dana"
            options={TIMES_OF_DAY}
          />
        </div>
        <div className="row">
          <Field form={form} name="duration_hours" label="Trajanje izleta (sati)" type="number" />
          <Field
            form={form}
            name="recommended_people"
            label="Preporučeni broj ribolovaca"
            type="number"
          />
        </div>
        <Field form={form} name="equipment" label="Oprema i mamci" multiline />
        <Field form={form} name="technique" label="Koraci / tehnika ribolova" multiline />

        <div className="field">
          <label htmlFor="image">
            Slika lokacije{location && ' (ostavi prazno da ostane postojeća)'}
          </label>
          <ImagePreview file={image} current={location?.image} />
          <input
            id="image"
            name="image"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(event) => {
              const file = event.target.files[0] ?? null
              setImage(file)
              form.setValue('image', null)
            }}
          />
          <span className="muted small">JPEG, PNG ili WebP, najviše 5 MB.</span>
          <FieldError name="image" error={form.errors.image} />
        </div>

        <fieldset>
          <legend>Dodatne oznake</legend>
          <div className="checks">
            {Object.entries(TAGS).map(([tag, label]) => (
              <label key={tag}>
                <input
                  type="checkbox"
                  name={tag}
                  checked={form.values[tag]}
                  onChange={form.onChange}
                />
                {label}
              </label>
            ))}
          </div>
        </fieldset>

        {Object.values(form.errors).some(Boolean) && (
          <p className="error" role="alert">
            Proveri označena polja.
          </p>
        )}
        {form.message && Object.values(form.errors).every((error) => !error) && (
          <p className="error" role="alert">
            {form.message}
          </p>
        )}
        <button type="submit" disabled={form.busy}>
          {location ? 'Sačuvaj izmene' : 'Objavi lokaciju'}
        </button>
      </form>
    </section>
  )
}

function ImagePreview({ file, current }) {
  const [url, setUrl] = useState(null)

  useEffect(() => {
    if (!file) return undefined
    const objectUrl = URL.createObjectURL(file)
    setUrl(objectUrl)
    return () => {
      URL.revokeObjectURL(objectUrl)
      setUrl(null)
    }
  }, [file])

  const source = url ?? (current && imageUrl(current))
  return source ? <img className="preview" src={source} alt="Izabrana slika" /> : null
}
