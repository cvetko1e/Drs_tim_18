import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../context/AuthContext.jsx'
import LoadState from './LoadState.jsx'

/** Štiti ekrane na klijentu. Prava zaista proverava Engine na svakoj ruti. */
export default function RequireAuth({ role }) {
  const { user, loading, error, refresh } = useAuth()
  const location = useLocation()

  if (!user) {
    if (loading) return <LoadState />
    if (error && error.status !== 401) return <LoadState error={error} reload={refresh} />
    return <Navigate to="/prijava" replace state={{ from: location.pathname }} />
  }
  if (role && user.role !== role) {
    return <p className="error">Nemaš dozvolu za ovu stranicu.</p>
  }
  return <Outlet />
}
