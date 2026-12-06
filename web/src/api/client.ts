// The one place that knows how to reach the API. Pages call the typed
// functions in this folder instead of using fetch directly.
const API_URL = import.meta.env.VITE_API_URL

/** A failed API response. Carries the HTTP status so pages can tell
 *  "this does not exist" (404) apart from "something is broken", and the
 *  API's own explanation (`detail`) so forms can show it. */
export class ApiError extends Error {
  readonly status: number
  /** The "detail" of the API's JSON error body: a sentence for most errors,
   *  a list of per-field problems for validation errors (422). */
  readonly detail: unknown

  constructor(status: number, message: string, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

type Params = Record<string, string | number | undefined>

export function get<T>(path: string, params: Params = {}): Promise<T> {
  const url = apiUrl(path)
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) url.searchParams.set(key, String(value))
  }
  return send<T>('GET', path, url)
}

// `body`, when given, is sent as JSON.
export function post<T>(path: string, body?: unknown): Promise<T> {
  return send<T>('POST', path, apiUrl(path), body)
}

export function put<T>(path: string, body?: unknown): Promise<T> {
  return send<T>('PUT', path, apiUrl(path), body)
}

/** PATCH changes only the fields present in `body`. */
export function patch<T>(path: string, body: unknown): Promise<T> {
  return send<T>('PATCH', path, apiUrl(path), body)
}

/** DELETE ("delete" is a reserved word in JavaScript, hence the short name). */
export function del<T>(path: string): Promise<T> {
  return send<T>('DELETE', path, apiUrl(path))
}

/** In production VITE_API_URL is the relative "/api/v1" (same origin), so
 *  resolve it against the page's own address; a full URL passes through. */
export function apiUrl(path: string): URL {
  return new URL(`${API_URL}${path}`, window.location.origin)
}

/** True when the API says the thing does not exist. 422 counts too: it is
 *  what the API answers for an id that cannot be valid, like /watch/abc. */
export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 422)
}

// --- Signing in -----------------------------------------------------------
//
// The access token lives only in this variable: never in localStorage, where
// any script on the page could read it. It is lost on reload, and that is
// fine: the browser still holds the refresh cookie (which JavaScript cannot
// see), and refreshAccessToken() turns that into a new access token.

let accessToken: string | null = null
let refreshing: Promise<boolean> | null = null
let sessionRestored: Promise<boolean> | null = null

/** On a fresh page load, try once to sign back in with the refresh cookie.
 *  Every API call waits for this, so the first requests of a signed-in
 *  visitor already carry their token (and get their own liked_by_me). */
export function restoreSession(): Promise<boolean> {
  sessionRestored ??= refreshAccessToken()
  return sessionRestored
}

/** Ask the API for a new access token using the refresh cookie.
 *  Resolves to whether we are signed in afterwards. */
export function refreshAccessToken(): Promise<boolean> {
  // Several requests can get a 401 at the same moment; they share one refresh.
  refreshing ??= sendOnce<{ access_token: string }>('POST', '/auth/refresh', apiUrl('/auth/refresh'))
    .then((result) => {
      accessToken = result.access_token
      return true
    })
    .catch(() => {
      accessToken = null
      return false
    })
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

export function hasAccessToken(): boolean {
  return accessToken !== null
}

export function clearAccessToken(): void {
  accessToken = null
}

async function send<T>(method: string, path: string, url: URL, body?: unknown): Promise<T> {
  if (!isAuthRoute(path)) await restoreSession()
  try {
    return await sendOnce<T>(method, path, url, body)
  } catch (error) {
    // 401 with a token means it expired (they last 15 minutes): get a new
    // one and try once more. Auth routes are excluded to avoid a loop.
    const expired = error instanceof ApiError && error.status === 401 && accessToken !== null
    if (expired && !isAuthRoute(path) && (await refreshAccessToken())) {
      return sendOnce<T>(method, path, url, body)
    }
    throw error
  }
}

async function sendOnce<T>(method: string, path: string, url: URL, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {}
  if (accessToken && !isAuthRoute(path)) headers.Authorization = `Bearer ${accessToken}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  const response = await fetch(url, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    // Only the auth routes use cookies. In development the API is on another
    // port, and the browser sends cookies there only when asked to.
    credentials: isAuthRoute(path) ? 'include' : 'same-origin',
  })
  if (!response.ok) {
    // Error bodies look like {"detail": ...}; tolerate anything else.
    const detail = await response
      .json()
      .then((data: { detail?: unknown }) => data?.detail)
      .catch(() => undefined)
    throw new ApiError(
      response.status,
      `${method} ${path} failed with status ${response.status}`,
      detail,
    )
  }
  // 204 No Content (logout, deletes) has no body to parse.
  return (response.status === 204 ? undefined : await response.json()) as T
}

function isAuthRoute(path: string): boolean {
  return path.startsWith('/auth/')
}
