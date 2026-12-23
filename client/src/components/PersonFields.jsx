import { GENDERS } from '../labels.js'
import Field from './Field.jsx'

/** Lični podaci, zajednički za registraciju i izmenu profila. */
export default function PersonFields({ form }) {
  return (
    <>
      <div className="row">
        <Field form={form} name="first_name" label="Ime" autoComplete="given-name" />
        <Field form={form} name="last_name" label="Prezime" autoComplete="family-name" />
      </div>
      <Field form={form} name="email" label="Email" type="email" autoComplete="email" />
      <div className="row">
        <Field form={form} name="birth_date" label="Datum rođenja" type="date" />
        <Field form={form} name="gender" label="Pol" options={GENDERS} />
      </div>
      <Field form={form} name="country" label="Država" autoComplete="country-name" />
      <div className="row wide-first">
        <Field form={form} name="street" label="Ulica" />
        <Field form={form} name="street_number" label="Broj" />
      </div>
    </>
  )
}
