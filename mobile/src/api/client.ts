// The one place that knows how to reach the API. Screens call the typed
// functions in this folder instead of using fetch directly (the same rule
// as web/src/api/).

import { deleteRefreshToken, loadRefreshToken, saveRefreshToken } from './tokenStore'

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

// `body`, when given, is sent as JSON.
export function post<T>(path: string, body?: unknown): Promise<T> {
  return send<T>('POST', path, body)
}

export function put<T>(path: string): Promise<T> {
  return send<T>('PUT', path)
}

/** DELETE ("delete" is a reserved word in JavaScript, hence the short name). */
export function del<T>(path: string): Promise<T> {
  return send<T>('DELETE', path)
}

/** The full address of an API path, for links the phone's browser opens. */
export function apiUrl(path: string): string {
  return `${API_URL}${path}`
}

/** True when the API says the thing does not exist. 422 counts too: it is
 *  what the API answers for an id that cannot be valid, like watch/abc. */
export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 422)
}

// --- Signing in -----------------------------------------------------------
//
// Two tokens, as on the website. The access token lives only in this
// variable and lasts 15 minutes. The refresh token is kept in the phone's
// keychain (tokenStore.ts) and its only use is to get a new access token.

let accessToken: string | null = null
let refreshing: Promise<boolean> | null = null
let sessionRestored: Promise<boolean> | null = null

export type Tokens = { access_token: string; refresh_token: string }

/** When the app starts, sign back in with the stored refresh token. Every
 *  API call waits for this, so the first requests of a signed-in user
 *  already carry their token (and get their own liked_by_me). */
export function restoreSession(): Promise<boolean> {
  sessionRestored ??= refreshAccessToken()
  return sessionRestored
}

/** Ask the API for a new access token. Resolves to whether we are signed
 *  in afterwards. */
export function refreshAccessToken(): Promise<boolean> {
  // Several requests can get a 401 at the same moment; they share one refresh.
  refreshing ??= tryRefresh().finally(() => {
    refreshing = null
  })
  return refreshing
}

async function tryRefresh(): Promise<boolean> {
  const refreshToken = await loadRefreshToken()
  if (!refreshToken) {
    accessToken = null
    return false
  }
  try {
    const result = await sendOnce<{ access_token: string }>('POST', '/auth/mobile/refresh', {
      refresh_token: refreshToken,
    })
    accessToken = result.access_token
    return true
  } catch (error) {
    accessToken = null
    if (error instanceof ApiError && error.status === 401) {
      // The API refused the token (expired after 30 days, or the account
      // is gone): it is useless now, so forget it.
      await deleteRefreshToken()
    } else {
      // The API could not be reached. The token may still be good, so
      // keep it and let the next request try to restore the session again.
      sessionRestored = null
    }
    return false
  }
}

export function hasAccessToken(): boolean {
  return accessToken !== null
}

/** Called after a successful sign-in. */
export async function startSession(tokens: Tokens): Promise<void> {
  await saveRefreshToken(tokens.refresh_token)
  accessToken = tokens.access_token
  sessionRestored = Promise.resolve(true)
}

/** Forget both tokens: the app is signed out. */
export async function endSession(): Promise<void> {
  accessToken = null
  sessionRestored = Promise.resolve(false)
  await deleteRefreshToken()
}

async function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  if (!isAuthRoute(path)) await restoreSession()
  try {
    return await sendOnce<T>(method, path, body)
  } catch (error) {
    // 401 with a token means it expired: get a new one and try once more.
    // Auth routes are excluded to avoid a loop.
    const expired = error instanceof ApiError && error.status === 401 && accessToken !== null
    if (expired && !isAuthRoute(path) && (await refreshAccessToken())) {
      return sendOnce<T>(method, path, body)
    }
    throw error
  }
}

async function sendOnce<T>(method: string, path: string, body?: unknown): Promise<T> {
  if (!API_URL) {
    throw new Error('EXPO_PUBLIC_API_URL is not set (see "Run the mobile app" in the README)')
  }
  const headers: Record<string, string> = {}
  if (accessToken && !isAuthRoute(path)) headers.Authorization = `Bearer ${accessToken}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  // fetch itself throws when the API cannot be reached at all; screens
  // show that as "Something went wrong" with a retry button.
  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    throw new ApiError(response.status, `${method} ${path} failed with status ${response.status}`)
  }
  // 204 No Content (sign-out) has no body to parse.
  return (response.status === 204 ? undefined : await response.json()) as T
}

function isAuthRoute(path: string): boolean {
  return path.startsWith('/auth/')
}
