// Signing in and out. Sign-in happens in the phone's browser:
//
// 1. startSignIn() opens the API's GitHub login page in a browser sheet.
// 2. After GitHub, the API sends the browser to this app's address with a
//    one-time code: .../auth?code=...
// 3. finishSignIn() swaps the code for tokens (api/auth.ts).

import * as Linking from 'expo-linking'
import * as WebBrowser from 'expo-web-browser'
import { Alert } from 'react-native'
import { loginUrl, signInWithCode, signOut as forgetSession } from './api/auth'
import { CURRENT_USER_KEY, PRIVATE_QUERY_KEYS, queryClient } from './queryClient'

// How long after pressing "Sign in" a code is still accepted. It matches
// the time the API allows for the visit to GitHub.
const SIGN_IN_WINDOW_MS = 10 * 60 * 1000

let startedAt: number | null = null
// A code works only once, and it can reach us twice (see app/auth.tsx),
// so remember the attempt for each code and share it.
const attempts = new Map<string, Promise<void>>()

/** Open GitHub sign-in. Resolves once the browser sheet is closed. */
export async function startSignIn(): Promise<void> {
  // In a built app this is ireally://auth; in Expo Go, exp://<address>/--/auth.
  const redirect = Linking.createURL('auth')
  startedAt = Date.now()
  try {
    const result = await WebBrowser.openAuthSessionAsync(loginUrl(redirect), redirect)
    // "success" means the browser was sent back to our address. Anything
    // else: the person closed the sheet.
    if (result.type !== 'success') return
    const { code } = Linking.parse(result.url).queryParams ?? {}
    // No code: sign-in was cancelled on GitHub.
    if (typeof code === 'string') await finishSignIn(code)
  } catch {
    Alert.alert('Could not sign in', 'Please try again.')
  }
}

/** Swap a one-time code for tokens, then reload everything as the
 *  signed-in user. Safe to call twice with the same code. */
export function finishSignIn(code: string): Promise<void> {
  // Only accept a code if this app asked for one a moment ago. Otherwise
  // a link made by someone else (ireally://auth?code=...) could sign the
  // app in to *their* account without the user noticing.
  if (startedAt === null || Date.now() - startedAt > SIGN_IN_WINDOW_MS) {
    return Promise.reject(new Error('No sign-in is in progress'))
  }
  let attempt = attempts.get(code)
  if (!attempt) {
    attempt = signInWithCode(code).then(() => {
      startedAt = null
      // Everything on screen was fetched as a visitor. Fetch it again:
      // who is signed in, and each video's liked_by_me.
      void queryClient.invalidateQueries()
    })
    attempts.set(code, attempt)
  }
  return attempt
}

export async function signOut(): Promise<void> {
  try {
    await forgetSession()
  } finally {
    // Whatever happened, show the signed-out state straight away.
    queryClient.setQueryData(CURRENT_USER_KEY, null)
    // Forget data that belongs to the account (feed, subscriptions).
    for (const queryKey of PRIVATE_QUERY_KEYS) queryClient.removeQueries({ queryKey })
    // Videos were fetched as the signed-in user (liked_by_me); load them
    // again as a visitor.
    void queryClient.invalidateQueries({
      predicate: (query) => query.queryKey[0] !== CURRENT_USER_KEY[0],
    })
  }
}

/** For buttons that need an account: ask a visitor whether to sign in.
 *  They stay on the same screen either way. */
export function offerSignIn(reason: string): void {
  Alert.alert('Sign in', reason, [
    { text: 'Not now', style: 'cancel' },
    { text: 'Sign in with GitHub', onPress: () => void startSignIn() },
  ])
}
