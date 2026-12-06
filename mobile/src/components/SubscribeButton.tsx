import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import { subscribe, unsubscribe } from '../api/channels'
import type { Channel } from '../api/types'
import { formatSubscribers } from '../format'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { channelQueryOptions, PRIVATE_QUERY_KEYS } from '../queryClient'
import { offerSignIn } from '../signIn'
import { colors } from '../theme'

/** Subscribe / Subscribed button with the subscriber count. It loads the
 *  channel itself, so any screen can use it knowing only the slug. */
export default function SubscribeButton({ slug }: { slug: string }) {
  const { user } = useCurrentUser()
  const queryClient = useQueryClient()
  const { queryKey } = channelQueryOptions(slug)
  const { data: channel } = useQuery(channelQueryOptions(slug))

  // The same optimistic pattern as LikeButton: change the screen first,
  // undo on failure, and take the API's numbers on success.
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

  function handlePress(subscribed: boolean) {
    if (!user) {
      // Visitors can see the count; subscribing needs an account.
      offerSignIn('Sign in to subscribe to channels.')
      return
    }
    mutation.mutate(!subscribed)
  }

  const subscribed = channel.subscribed_by_me
  return (
    <View>
      <View style={styles.row}>
        <Pressable
          onPress={() => handlePress(subscribed)}
          disabled={mutation.isPending || user === undefined}
          style={[styles.button, subscribed && styles.buttonOn]}
          accessibilityRole="button"
          accessibilityState={{ selected: subscribed }}
        >
          <Text style={[styles.text, subscribed && styles.textOn]}>
            {subscribed ? 'Subscribed' : 'Subscribe'}
          </Text>
        </Pressable>
        <Text style={styles.count}>{formatSubscribers(channel.subscriber_count)}</Text>
      </View>
      {mutation.isError && (
        <Text style={styles.error} accessibilityRole="alert">
          Could not save. Please try again.
        </Text>
      )}
    </View>
  )
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  // Dark while there is something to do (subscribe), quiet once done.
  button: { borderRadius: 999, borderWidth: 1, borderColor: colors.text, backgroundColor: colors.text, paddingHorizontal: 16, paddingVertical: 7 },
  buttonOn: { borderColor: colors.faint, backgroundColor: colors.card },
  text: { fontSize: 14, color: '#ffffff' },
  textOn: { color: colors.text },
  count: { fontSize: 13, color: colors.muted },
  error: { marginTop: 4, fontSize: 12, color: colors.danger },
})
