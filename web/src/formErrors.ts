import { ApiError } from './api/client'

/** What a form shows after a failed save: one message per field where the
 *  API named a field, and/or one message for the form as a whole. */
export type FormErrors = {
  form?: string
  fields: Record<string, string>
}

export const NO_ERRORS: FormErrors = { fields: {} }

type ValidationItem = { loc?: unknown[]; msg?: string }

/** Turn whatever a mutation threw into messages for a form. */
export function toFormErrors(error: unknown): FormErrors {
  if (!(error instanceof ApiError)) {
    return { form: 'Could not reach iReally.dev. Please try again.', fields: {} }
  }
  // Conflicts, bad YouTube links and so on: the API sends one sentence.
  if (typeof error.detail === 'string') return { form: error.detail, fields: {} }

  // Validation errors (422): a list like
  //   [{ "loc": ["body", "slug"], "msg": "Value error, must be 3 to 40 characters long" }]
  if (Array.isArray(error.detail)) {
    const errors: FormErrors = { fields: {} }
    for (const item of error.detail as ValidationItem[]) {
      const field = item.loc?.[item.loc.length - 1]
      const message = tidy(item.msg ?? 'Invalid value')
      if (typeof field === 'string' && item.loc?.[0] === 'body') errors.fields[field] ??= message
      else errors.form ??= message
    }
    return errors
  }
  return { form: 'Something went wrong. Please try again.', fields: {} }
}

/** "Value error, must be…" -> "Must be…", "String should have…" -> "Should have…" */
function tidy(message: string): string {
  const text = message.replace(/^Value error, /, '').replace(/^(String|Input) /, '')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** Empty or blank text boxes are sent as null ("no value"). */
export function textOrNull(value: string): string | null {
  const trimmed = value.trim()
  return trimmed === '' ? null : trimmed
}
