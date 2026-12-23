import { Link, Navigate, useLocation } from 'react-router'
import Field from '../components/Field.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useForm } from '../hooks/useForm.js'
import { validateLogin } from '../validation.js'

export default function LoginPage() {
  const { user, login } = useAuth()
  const { state } = useLocation()
  const form = useForm({ email: state?.registered ?? '', password: '' }, validateLogin)

  if (user) return <Navigate to={state?.from ?? '/'} replace />

  return (
    <section className="card narrow">
      <h1>Prijava</h1>
      {state?.registered && <p className="ok">Nalog je napravljen. Sada se prijavi.</p>}
      <form onSubmit={form.onSubmit(login)} noValidate>
        <Field form={form} name="email" label="Email" type="email" autoComplete="username" />
        <Field
          form={form}
          name="password"
          label="Lozinka"
          type="password"
          autoComplete="current-password"
        />
        {form.message && (
          <p className="error" role="alert">
            {form.message}
          </p>
        )}
        <button type="submit" disabled={form.busy}>
          Prijavi se
        </button>
      </form>
      <p>
        Nemaš nalog? <Link to="/registracija">Registruj se</Link>
      </p>
    </section>
  )
}
