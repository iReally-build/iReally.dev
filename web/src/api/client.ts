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

export function get<T>(path: string, params: Params = {}): Promise<T> {
  const url = apiUrl(path)
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) url.searchParams.set(key, String(value))
  }
  return send<T>('GET', path, url)
}

// None of these send a body: so far the URL says everything.
export function post<T>(path: string): Promise<T> {
  return send<T>('POST', path, apiUrl(path))
}

export function put<T>(path: string): Promise<T> {
  return send<T>('PUT', path, apiUrl(path))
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

async function send<T>(method: string, path: string, url: URL): Promise<T> {
  if (!isAuthRoute(path)) await restoreSession()
  try {
    return await sendOnce<T>(method, path, url)
  } catch (error) {
    // 401 with a token means it expired (they last 15 minutes): get a new
    // one and try once more. Auth routes are excluded to avoid a loop.
    const expired = error instanceof ApiError && error.status === 401 && accessToken !== null
    if (expired && !isAuthRoute(path) && (await refreshAccessToken())) {
      return sendOnce<T>(method, path, url)
    }
    throw error
  }
}

async function sendOnce<T>(method: string, path: string, url: URL): Promise<T> {
  const headers: Record<string, string> = {}
  if (accessToken && !isAuthRoute(path)) headers.Authorization = `Bearer ${accessToken}`

  const response = await fetch(url, {
    method,
    headers,
    // Only the auth routes use cookies. In development the API is on another
    // port, and the browser sends cookies there only when asked to.
    credentials: isAuthRoute(path) ? 'include' : 'same-origin',
  })
  if (!response.ok) {
    throw new ApiError(response.status, `${method} ${path} failed with status ${response.status}`)
  }
  // 204 No Content (logout) has no body to parse.
  return (response.status === 204 ? undefined : await response.json()) as T
}

function isAuthRoute(path: string): boolean {
  return path.startsWith('/auth/')
}
