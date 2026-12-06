import * as SecureStore from 'expo-secure-store'

// Where the refresh token lives between app starts: the phone's keychain
// (iOS) or keystore (Android), which other apps cannot read. Whoever holds
// this token can sign in as the user for 30 days, so it never goes into
// ordinary storage.

const KEY = 'refresh_token'

export function loadRefreshToken(): Promise<string | null> {
  // If the keychain cannot be read, behave as signed out instead of crashing.
  return SecureStore.getItemAsync(KEY).catch(() => null)
}

export function saveRefreshToken(token: string): Promise<void> {
  return SecureStore.setItemAsync(KEY, token)
}

export function deleteRefreshToken(): Promise<void> {
  return SecureStore.deleteItemAsync(KEY).catch(() => {})
}
