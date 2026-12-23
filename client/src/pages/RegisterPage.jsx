import { Link, useNavigate } from 'react-router'
import { request } from '../api/client.js'
import Field from '../components/Field.jsx'
import PersonFields from '../components/PersonFields.jsx'
import { useForm } from '../hooks/useForm.js'
import { validateRegistration } from '../validation.js'

const EMPTY = {
  first_name: '',
  last_name: '',
  email: '',
  birth_date: '',
  gender: '',
  country: '',
  street: '',
  street_number: '',
  password: '',
  password_again: '',
}

export default function RegisterPage() {
  const navigate = useNavigate()
  const form = useForm(EMPTY, validateRegistration)

  async function register({ password_again: _, ...values }) {
    const user = await request('POST', '/auth/register', values)
    navigate('/prijava', { state: { registered: user.email } })
  }

  return (
    <section className="card narrow">
      <h1>Registracija</h1>
      <p className="muted">
        Novi nalog dobija ulogu ribolovac. Ulogu autora tražiš kasnije, sa svog profila.
      </p>
      <form onSubmit={form.onSubmit(register)} noValidate>
        <PersonFields form={form} />
        <div className="row">
          <Field
            form={form}
            name="password"
            label="Lozinka"
            type="password"
            autoComplete="new-password"
            hint="Najmanje 8 karaktera."
          />
          <Field
            form={form}
            name="password_again"
            label="Ponovi lozinku"
            type="password"
            autoComplete="new-password"
          />
        </div>
        {form.message && (
          <p className="error" role="alert">
            {form.message}
          </p>
        )}
        <button type="submit" disabled={form.busy}>
          Registruj se
        </button>
      </form>
      <p>
        Već imaš nalog? <Link to="/prijava">Prijavi se</Link>
      </p>
    </section>
  )
}
