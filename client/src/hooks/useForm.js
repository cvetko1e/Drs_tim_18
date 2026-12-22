import { useState } from 'react'

/** Stanje forme: vrednosti, greške po poljima, opšta poruka i slanje u toku. */
export function useForm(initialValues, validate) {
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  function setValue(name, value) {
    setValues((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: undefined }))
  }

  function onChange(event) {
    const { name, type, checked, value } = event.target
    setValue(name, type === 'checkbox' ? checked : value)
  }

  /** `send` se poziva samo ako provera prođe; greške Engine-a idu uz polja. */
  const onSubmit = (send) => async (event) => {
    event.preventDefault()
    const form = event.currentTarget
    const found = validate(values)
    setErrors(found)
    setMessage('')
    const [firstInvalid] = Object.keys(found)
    if (firstInvalid) {
      form.querySelector(`[name="${firstInvalid}"]`)?.focus()
      return
    }

    setBusy(true)
    try {
      await send(values)
    } catch (error) {
      setErrors(error.fields ?? {})
      setMessage(error.message)
    } finally {
      setBusy(false)
    }
  }

  return { values, errors, message, busy, setValues, setValue, onChange, onSubmit }
}
