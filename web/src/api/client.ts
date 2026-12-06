// The one place that knows how to reach the API. Pages call the typed
// functions in this folder instead of using fetch directly.
const API_URL = import.meta.env.VITE_API_URL

/** A failed API response. Carries the HTTP status so pages can tell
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

export async function get<T>(path: string, params: Params = {}): Promise<T> {
  const url = new URL(`${API_URL}${path}`)
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) url.searchParams.set(key, String(value))
  }

  return send<T>('GET', path, url)
}

/** POST without a body (all we need so far). */
export function post<T>(path: string): Promise<T> {
  return send<T>('POST', path, new URL(`${API_URL}${path}`))
}

async function send<T>(method: string, path: string, url: URL): Promise<T> {
  const response = await fetch(url, { method })
  if (!response.ok) {
    throw new ApiError(response.status, `${method} ${path} failed with status ${response.status}`)
  }
  return response.json() as Promise<T>
}

/** True when the API says the thing does not exist. 422 counts too: it is
 *  what the API answers for an id that cannot be valid, like /watch/abc. */
export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 422)
}
