import { Link, useSearchParams } from 'react-router'
import { imageUrl } from '../api/client.js'
import LoadState from '../components/LoadState.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useLoad } from '../hooks/useLoad.js'
import { WATER_TYPES, formatRating } from '../labels.js'

const EMPTY_TEXT = {
  '': 'Još nema objavljenih lokacija.',
  favorites: 'Nemaš omiljenih lokacija. Dodaješ ih sa stranice lokacije.',
  mine: 'Još nisi objavio nijednu lokaciju.',
}

export default function LocationsPage() {
  const { user } = useAuth()
  const [params] = useSearchParams()
  const filter = params.get('filter') ?? ''
  const { data, error, reload } = useLoad(filter ? `/locations?filter=${filter}` : '/locations')

  const tabs = [['', 'Sve']]
  if (user.role !== 'admin') tabs.push(['favorites', 'Omiljene'])
  if (user.role === 'autor') tabs.push(['mine', 'Moje'])

  return (
    <>
      <h1>Ribolovne lokacije</h1>
      {tabs.length > 1 && (
        <nav className="tabs" aria-label="Filter lokacija">
          {tabs.map(([value, label]) => (
            <Link
              key={value}
              to={value ? `/?filter=${value}` : '/'}
              aria-current={value === filter ? 'page' : undefined}
            >
              {label}
            </Link>
          ))}
        </nav>
      )}
      {!data && <LoadState error={error} reload={reload} />}
      {data?.length === 0 && <p className="muted">{EMPTY_TEXT[filter]}</p>}
      <ul className="grid">
        {data?.map((location) => (
          <li key={location.id}>
            <Link to={`/lokacije/${location.id}`} className="location-card">
              <img src={imageUrl(location.image)} alt="" loading="lazy" />
              <div>
                <h2>{location.name}</h2>
                <p className="muted">
                  {WATER_TYPES[location.water_type]} ·{' '}
                  {location.fish.map((fish) => fish.name).join(', ')}
                </p>
                <p className="small">
                  {location.average_rating === null
                    ? 'Bez ocena'
                    : `Ocena ${formatRating(location.average_rating)} (${location.rating_count})`}
                  {location.is_favorite && ' · U omiljenim'}
                </p>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
