import { BrowserRouter, Route, Routes } from 'react-router'
import Layout from './components/Layout.jsx'
import RequireAuth from './components/RequireAuth.jsx'
import { AuthProvider } from './context/AuthContext.jsx'
import AdminPage from './pages/AdminPage.jsx'
import { EditLocationPage, NewLocationPage } from './pages/LocationFormPage.jsx'
import LocationPage from './pages/LocationPage.jsx'
import LocationsPage from './pages/LocationsPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import ProfilePage from './pages/ProfilePage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import StatusPage from './pages/StatusPage.jsx'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/prijava" element={<LoginPage />} />
            <Route path="/registracija" element={<RegisterPage />} />
            <Route path="/stanje" element={<StatusPage />} />
            <Route element={<RequireAuth />}>
              <Route index element={<LocationsPage />} />
              <Route path="/lokacije/:id" element={<LocationPage />} />
              <Route path="/profil" element={<ProfilePage />} />
            </Route>
            <Route element={<RequireAuth role="autor" />}>
              <Route path="/lokacije/nova" element={<NewLocationPage />} />
              <Route path="/lokacije/:id/izmena" element={<EditLocationPage />} />
            </Route>
            <Route element={<RequireAuth role="admin" />}>
              <Route path="/admin" element={<AdminPage />} />
            </Route>
            <Route path="*" element={<h1>Stranica ne postoji</h1>} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
