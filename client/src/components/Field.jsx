/** Polje forme povezano sa useForm: natpis, unos i poruka o grešci. */
export default function Field({ form, name, id = name, label, options, multiline, hint, ...rest }) {
  const error = form.errors[name]
  const props = {
    id,
    name,
    value: form.values[name],
    onChange: form.onChange,
    'aria-invalid': Boolean(error),
    'aria-describedby': error ? `${id}-error` : undefined,
    ...rest,
  }

  let control = <input {...props} />
  if (multiline) control = <textarea rows={4} {...props} />
  if (options) {
    control = (
      <select {...props}>
        <option value="">Izaberi…</option>
        {Object.entries(options).map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    )
  }

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {control}
      {hint && <span className="muted small">{hint}</span>}
      <FieldError name={id} error={error} />
    </div>
  )
}

export function FieldError({ name, error }) {
  if (!error) return null
  return (
    <span className="error small" id={`${name}-error`}>
      {error}
    </span>
  )
}
