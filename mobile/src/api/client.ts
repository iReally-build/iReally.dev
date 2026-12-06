// The one place that knows how to reach the API. Screens call the typed
// functions in this folder instead of using fetch directly (the same rule
// as web/src/api/).

// Expo puts EXPO_PUBLIC_* variables into the app when it is bundled.
// On a real phone this must be an address the phone can reach: the
// computer's network address or https://ireally.dev/api/v1, not localhost.
const API_URL = process.env.EXPO_PUBLIC_API_URL

/** A failed API response. Carries the HTTP status so screens can tell
 *  "this does not exist" (404) apart from "something is broken". */
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type Params = Record<string, string | number | undefined>

export function get<T>(path: string, params: Params = {}): Promise<T> {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined)
    .map(([key, value]) => `${key}=${encodeURIComponent(String(value))}`)
    .join('&')
  return send<T>('GET', query ? `${path}?${query}` : path)
}

export function post<T>(path: string): Promise<T> {
  return send<T>('POST', path)
}

async function send<T>(method: string, path: string): Promise<T> {
  if (!API_URL) {
    throw new Error('EXPO_PUBLIC_API_URL is not set (see "Run the mobile app" in the README)')
  }
  // fetch itself throws when the API cannot be reached at all; screens
  // show that as "Something went wrong" with a retry button.
  const response = await fetch(`${API_URL}${path}`, { method })
  if (!response.ok) {
    throw new ApiError(response.status, `${method} ${path} failed with status ${response.status}`)
  }
  return (await response.json()) as T
}

/** True when the API says the thing does not exist. 422 counts too: it is
 *  what the API answers for an id that cannot be valid, like watch/abc. */
export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 422)
}
