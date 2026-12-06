import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { loginUrl } from '../api/auth'
import { subscribe, unsubscribe } from '../api/channels'
import type { Channel } from '../api/types'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { channelQueryOptions, PRIVATE_QUERY_KEYS } from '../queryKeys'

const counter = new Intl.NumberFormat('en', { notation: 'compact' })

/** Subscribe / Subscribed button with the subscriber count. It loads the
 *  channel itself, so any page can use it knowing only the slug. */
export default function SubscribeButton({ slug }: { slug: string }) {
  const { user } = useCurrentUser()
  const queryClient = useQueryClient()
  const { queryKey } = channelQueryOptions(slug)
  const { data: channel } = useQuery(channelQueryOptions(slug))

  // The same optimistic pattern as LikeButton: change the page first, undo
  // on failure, and take the API's numbers on success.
  const mutation = useMutation({
    mutationFn: (wanted: boolean) => (wanted ? subscribe(slug) : unsubscribe(slug)),
    onMutate: async (wanted) => {
      // exact: only the channel itself, not its video list under the same prefix.
      await queryClient.cancelQueries({ queryKey, exact: true })
      const previous = queryClient.getQueryData<Channel>(queryKey)
      queryClient.setQueryData<Channel>(queryKey, (cached) =>
        cached && {
          ...cached,
          subscribed_by_me: wanted,
          subscriber_count: Math.max(0, cached.subscriber_count + (wanted ? 1 : -1)),
        },
      )
      return { previous }
    },
    onError: (_error, _wanted, context) => {
      queryClient.setQueryData(queryKey, context?.previous)
    },
    onSuccess: (result) => {
      queryClient.setQueryData<Channel>(queryKey, (cached) =>
        cached && {
          ...cached,
          subscribed_by_me: result.subscribed,
          subscriber_count: result.subscriber_count,
        },
      )
      // The feed and the list of followed channels just changed.
      for (const key of PRIVATE_QUERY_KEYS) void queryClient.invalidateQueries({ queryKey: key })
    },
  })

  // Nothing to show until the channel has loaded (or if it failed to).
  if (!channel) return null

  function handleClick(subscribed: boolean) {
    if (!user) {
      // Visitors can see the count; subscribing needs an account.
      window.location.assign(loginUrl)
      return
    }
    mutation.mutate(!subscribed)
  }

  const subscribed = channel.subscribed_by_me
  const count = channel.subscriber_count
  return (
    <div className="flex items-center gap-3">
      <button
        type="button"
        onClick={() => handleClick(subscribed)}
        disabled={mutation.isPending}
        aria-pressed={subscribed}
        data-subscribe-button
        className={
          subscribed
            ? 'rounded-full border border-gray-300 bg-white px-4 py-1.5 text-sm hover:bg-gray-100'
            : 'rounded-full bg-gray-900 px-4 py-1.5 text-sm text-white hover:bg-gray-700'
        }
      >
        {subscribed ? 'Subscribed' : 'Subscribe'}
      </button>
      <span className="text-sm text-gray-600">
        {counter.format(count)} {count === 1 ? 'subscriber' : 'subscribers'}
      </span>
      {mutation.isError && (
        <span className="text-xs text-red-700" role="alert">
          Could not save. Please try again.
        </span>
      )}
    </div>
  )
}
