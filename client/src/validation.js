// Ista pravila kao u engine/app/schemas. Klijent javlja grešku odmah, a
// Engine svejedno proverava sve ponovo. Svaka funkcija vraća {polje: poruka}.

const REQUIRED = 'Polje je obavezno.'

function requireTexts(values, limits) {
  const errors = {}
  for (const [field, max] of Object.entries(limits)) {
    const value = (values[field] ?? '').trim()
    if (!value) errors[field] = REQUIRED
    else if (value.length > max) errors[field] = `Najviše ${max} karaktera.`
  }
  return errors
}

function checkNumber(errors, values, field, low, high, integer = false) {
  const text = String(values[field] ?? '').trim()
  const value = Number(text)
  if (!text) errors[field] = REQUIRED
  else if (!Number.isFinite(value)) errors[field] = 'Unesi broj.'
  else if (integer && !Number.isInteger(value)) errors[field] = 'Unesi ceo broj.'
  else if (value < low || value > high) errors[field] = `Vrednost mora biti od ${low} do ${high}.`
}

function checkPassword(errors, field, value) {
  if (value.length < 8 || value.length > 128) {
    errors[field] = 'Lozinka mora imati od 8 do 128 karaktera.'
  }
}

export function validateProfile(values) {
  const errors = requireTexts(values, {
    first_name: 50,
    last_name: 50,
    email: 254,
    country: 60,
    street: 100,
    street_number: 10,
  })
  if (!errors.email && !/^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$/.test(values.email.trim())) {
    errors.email = 'Unesi ispravnu email adresu.'
  }
  if (!values.birth_date) errors.birth_date = 'Unesi ispravan datum.'
  else if (values.birth_date < '1900-01-01' || new Date(values.birth_date) > new Date()) {
    errors.birth_date = 'Datum mora biti u prošlosti, posle 1900. godine.'
  }
  if (!values.gender) errors.gender = 'Izaberi jednu od ponuđenih vrednosti.'
  return errors
}

export function validateRegistration(values) {
  const errors = validateProfile(values)
  checkPassword(errors, 'password', values.password)
  if (values.password !== values.password_again) {
    errors.password_again = 'Lozinke se ne poklapaju.'
  }
  return errors
}

export function validateLogin(values) {
  const errors = {}
  if (!values.email.trim()) errors.email = REQUIRED
  if (!values.password) errors.password = REQUIRED
  return errors
}

export function validatePasswordChange(values) {
  const errors = {}
  if (!values.current_password) errors.current_password = REQUIRED
  checkPassword(errors, 'new_password', values.new_password)
  return errors
}

export function validateLocation(values) {
  const errors = requireTexts(values, { name: 120, equipment: 2000, technique: 4000 })
  checkNumber(errors, values, 'latitude', -90, 90)
  checkNumber(errors, values, 'longitude', -180, 180)
  checkNumber(errors, values, 'duration_hours', 1, 240, true)
  checkNumber(errors, values, 'recommended_people', 1, 50, true)
  for (const field of ['water_type', 'season', 'time_of_day', 'difficulty']) {
    if (!values[field]) errors[field] = 'Izaberi jednu od ponuđenih vrednosti.'
  }
  if (values.fish_ids.length === 0) errors.fish_ids = 'Izaberi bar jednu vrstu ribe.'
  return errors
}

export const validateComment = (values) => requireTexts(values, { title: 120, text: 2000 })
export const validateRejection = (values) => requireTexts(values, { reason: 500 })

export function validateImage(file, required = true) {
  if (!file) return required ? 'Izaberi sliku.' : null
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    return 'Dozvoljene su JPEG, PNG i WebP slike.'
  }
  return file.size > 5 * 1024 * 1024 ? 'Slika može imati najviše 5 MB.' : null
}
