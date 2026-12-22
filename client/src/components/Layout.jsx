import { NavLink, Outlet, useNavigate } from 'react-router'
import { useAuth } from '../context/AuthContext.jsx'
import { ROLES } from '../labels.js'

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/prijava', { replace: true })
  }

  return (
    <>
      <header className="topbar">
        <nav>
          <NavLink to="/" className="brand">
            Ribolovne lokacije
          </NavLink>
          {user && (
            <NavLink to="/" end>
              Lokacije
            </NavLink>
          )}
          {user?.role === 'autor' && <NavLink to="/lokacije/nova">Nova lokacija</NavLink>}
          {user?.role === 'admin' && <NavLink to="/admin">Administracija</NavLink>}
          <span className="spacer" />
          {user ? (
            <>
              <NavLink to="/profil">
                {user.first_name} ({ROLES[user.role]})
              </NavLink>
              <button type="button" className="secondary" onClick={handleLogout}>
                Odjava
              </button>
            </>
          ) : (
            <>
              <NavLink to="/prijava">Prijava</NavLink>
              <NavLink to="/registracija">Registracija</NavLink>
            </>
          )}
        </nav>
      </header>
      <main className="page">
        <Outlet />
      </main>
    </>
  )
}
