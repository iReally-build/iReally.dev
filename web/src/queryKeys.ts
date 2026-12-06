import { queryOptions } from '@tanstack/react-query'
import { getChannel } from './api/channels'

// Query keys that more than one file needs. Two components using the same
// key share one request and one cached answer.

/** The channel query, used by the channel page and every subscribe button. */
export function channelQueryOptions(slug: string) {
  return queryOptions({ queryKey: ['channel', slug], queryFn: () => getChannel(slug) })
}

export const FEED_KEY = ['feed']
export const SUBSCRIPTIONS_KEY = ['subscriptions']

// Everything the Studio loads lives under this one prefix.
export const STUDIO_KEY = ['studio']
export const MY_CHANNEL_KEY = [...STUDIO_KEY, 'channel']
export const MY_PROJECTS_KEY = [...STUDIO_KEY, 'projects']
export const MY_VIDEOS_KEY = [...STUDIO_KEY, 'videos']

// Everything the admin pages load lives under this prefix.
export const ADMIN_KEY = ['admin']

/** Data that belongs to the signed-in account; dropped on sign-out. */
export const PRIVATE_QUERY_KEYS = [FEED_KEY, SUBSCRIPTIONS_KEY, STUDIO_KEY, ADMIN_KEY]
