import { apiUrl, clearAccessToken, get, hasAccessToken, post, restoreSession } from './client'
import type { CurrentUser } from './types'

/** Where "Sign in with GitHub" points. A normal link, not a fetch: the
 *  browser has to leave for github.com and come back. */
export const loginUrl = apiUrl('/auth/github/login').toString()

/** The signed-in user, or null for a visitor. On a fresh page load this is
 *  waits for the refresh cookie to be turned into an access token. */
export async function getCurrentUser(): Promise<CurrentUser | null> {
  await restoreSession()
  if (!hasAccessToken()) return null
  return get<CurrentUser>('/me')
}

export async function logout(): Promise<void> {
  await post<void>('/auth/logout')
  clearAccessToken()
}
