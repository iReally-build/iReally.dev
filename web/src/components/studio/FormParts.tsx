import type { ReactNode } from 'react'
import type { FormErrors } from '../../formErrors'

// Small building blocks shared by every Studio form.

export const INPUT =
  'mt-1 block w-full rounded border border-gray-300 bg-white px-3 py-2 text-sm focus:border-gray-900 focus:outline-none'
export const PRIMARY_BUTTON =
  'rounded bg-gray-900 px-4 py-2 text-sm text-white hover:bg-gray-700 disabled:opacity-50'
export const PLAIN_BUTTON =
  'rounded border border-gray-300 bg-white px-3 py-1.5 text-sm hover:bg-gray-100 disabled:opacity-50'
export const DANGER_BUTTON =
  'rounded border border-red-300 bg-white px-3 py-1.5 text-sm text-red-700 hover:bg-red-50 disabled:opacity-50'

type FieldProps = {
  label: string
  /** The API's name for this field; its error (if any) is shown below it. */
  name: string
  errors: FormErrors
  hint?: string
  children: ReactNode
}

/** A labelled input with its hint and its error message. */
export function Field({ label, name, errors, hint, children }: FieldProps) {
  const error = errors.fields[name]
  return (
    <label className="block text-sm font-medium text-gray-800" data-field={name}>
      {label}
      {children}
      {hint && !error && <span className="mt-1 block text-xs font-normal text-gray-500">{hint}</span>}
      {error && (
        <span className="mt-1 block text-xs font-normal text-red-700" role="alert">
          {error}
        </span>
      )}
    </label>
  )
}

/** The message for the form as a whole (conflicts, network problems). */
export function FormMessage({ errors }: { errors: FormErrors }) {
  if (!errors.form) return null
  return (
    <p className="rounded bg-red-50 px-3 py-2 text-sm text-red-800" role="alert" data-form-error>
      {errors.form}
    </p>
  )
}

/** A titled white card for one part of the Studio. */
export function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-gray-200 bg-white p-5" aria-label={title}>
      <h2 className="mb-4 text-lg font-semibold">{title}</h2>
      {children}
    </section>
  )
}
