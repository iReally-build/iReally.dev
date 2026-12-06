import { QueryClient, queryOptions } from '@tanstack/react-query'
import { ApiError } from './api/client'
import { getChannel } from './api/channels'

/** The app's one cache of API answers. It lives in its own file because
 *  signing in and out (signIn.ts) must reach it from outside any screen. */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Retry once for network hiccups and server errors, but never for a
      // 4xx: asking again will not make a missing video appear.
      retry: (failureCount, error) =>
        failureCount < 1 && !(error instanceof ApiError && error.status < 500),
    },
  },
})

// Query keys that more than one file needs. Two components using the same
// key share one request and one cached answer.

export const CURRENT_USER_KEY = ['me']
export const FEED_KEY = ['feed']
export const SUBSCRIPTIONS_KEY = ['subscriptions']

/** Data that belongs to the signed-in account; dropped on sign-out. */
export const PRIVATE_QUERY_KEYS = [FEED_KEY, SUBSCRIPTIONS_KEY]

/** The channel query, used by the channel screen and every subscribe button. */
export function channelQueryOptions(slug: string) {
  return queryOptions({ queryKey: ['channel', slug], queryFn: () => getChannel(slug) })
}
