import {
  apiUrl,
  endSession,
  get,
  hasAccessToken,
  post,
  restoreSession,
  startSession,
  type Tokens,
} from './client'
import { loadRefreshToken } from './tokenStore'
import type { CurrentUser } from './types'

/** The page to open in the phone's browser to sign in with GitHub.
 *  `redirect` is the app address the browser returns to afterwards. */
export function loginUrl(redirect: string): string {
  return apiUrl(`/auth/github/login?client=mobile&redirect=${encodeURIComponent(redirect)}`)
}

/** Finish signing in: swap the one-time code from the redirect for tokens. */
export async function signInWithCode(code: string): Promise<void> {
  await startSession(await post<Tokens>('/auth/mobile/token', { code }))
}

/** The signed-in user, or null for a visitor. When the app has just
 *  started, this waits for the stored session to be restored. */
export async function getCurrentUser(): Promise<CurrentUser | null> {
  await restoreSession()
  if (hasAccessToken()) return get<CurrentUser>('/me')
  // No access token, yet a refresh token is still stored: the API could
  // not be reached. That is "unknown", not "signed out".
  if (await loadRefreshToken()) throw new Error('Could not reach the API to restore the session')
  return null
}

export async function signOut(): Promise<void> {
  // Deleting our tokens is what signs out; the call only informs the API.
  await endSession()
  await post<void>('/auth/mobile/logout').catch(() => {})
}
