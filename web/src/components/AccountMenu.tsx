import { useQueryClient } from '@tanstack/react-query'
import { loginUrl, logout } from '../api/auth'
import { CURRENT_USER_KEY, useCurrentUser } from '../hooks/useCurrentUser'
import { PRIVATE_QUERY_KEYS } from '../queryKeys'

/** The right side of the header: a sign-in link, or who is signed in. */
export default function AccountMenu() {
  const { user, isLoading } = useCurrentUser()
  const queryClient = useQueryClient()

  // Show nothing while checking, so "Sign in" does not flash for a moment
  // at people who are already signed in.
  if (isLoading) return null

  if (!user) {
    return (
      <a
        href={loginUrl}
        className="rounded bg-gray-900 px-3 py-1.5 text-sm text-white hover:bg-gray-700"
      >
        Sign in with GitHub
      </a>
    )
  }

  async function handleSignOut() {
    try {
      await logout()
    } finally {
      // Whatever happened, show the signed-out state straight away.
      queryClient.setQueryData(CURRENT_USER_KEY, null)
      // Forget data that belongs to the account (feed, subscriptions).
      for (const queryKey of PRIVATE_QUERY_KEYS) queryClient.removeQueries({ queryKey })
      // Videos were fetched as the signed-in user (liked_by_me); load them
      // again as a visitor. Signing in needs no such step: it is a full
      // page load, so everything is fetched fresh.
      void queryClient.invalidateQueries({
        predicate: (query) => query.queryKey[0] !== CURRENT_USER_KEY[0],
      })
    }
  }

  return (
    <div className="flex items-center gap-3 text-sm">
      {user.avatar_url && <img src={user.avatar_url} alt="" className="h-8 w-8 rounded-full" />}
      <span className="font-medium">{user.username}</span>
      <button type="button" onClick={handleSignOut} className="text-gray-600 hover:underline">
        Sign out
      </button>
    </div>
  )
}
