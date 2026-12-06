import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Link, Stack } from 'expo-router'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import { listFeed, listSubscriptions } from '../api/me'
import PagedVideoList from '../components/PagedVideoList'
import { Loading } from '../components/ScreenState'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { FEED_KEY, SUBSCRIPTIONS_KEY } from '../queryClient'
import { startSignIn } from '../signIn'
import { colors } from '../theme'

/** New videos from the channels the signed-in user follows. */
export default function Subscriptions() {
  const { user, isLoading } = useCurrentUser()
  const signedIn = Boolean(user)

  // `enabled` keeps these from running (and failing with 401) for visitors.
  const feed = useInfiniteQuery({
    queryKey: FEED_KEY,
    queryFn: ({ pageParam }) => listFeed(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
    enabled: signedIn,
  })
  const channels = useQuery({
    queryKey: SUBSCRIPTIONS_KEY,
    queryFn: listSubscriptions,
    enabled: signedIn,
  })

  const title = <Stack.Screen options={{ title: 'Subscriptions' }} />
  if (isLoading) {
    return (
      <>
        {title}
        <Loading />
      </>
    )
  }

  if (!user) {
    return (
      <View style={styles.center}>
        {title}
        <Text style={styles.message}>Sign in to see your subscriptions.</Text>
        <Pressable style={styles.button} onPress={() => void startSignIn()} accessibilityRole="button">
          <Text style={styles.buttonText}>Sign in with GitHub</Text>
        </Pressable>
      </View>
    )
  }

  if (channels.data?.length === 0) {
    return (
      <View style={styles.center}>
        {title}
        <Text style={styles.message}>You are not following any channels yet.</Text>
        <Text style={styles.hint}>
          Tap Subscribe on a channel or under a video, and its new videos will show up here.
        </Text>
        <Link href="/" style={styles.link}>
          Find something to watch
        </Link>
      </View>
    )
  }

  const followed = channels.data && (
    <View style={styles.channels} accessibilityLabel="Channels you follow">
      {channels.data.map((channel) => (
        <Link key={channel.slug} href={`/c/${channel.slug}`} style={styles.channel}>
          {channel.name}
        </Link>
      ))}
    </View>
  )

  return (
    <>
      {title}
      <PagedVideoList
        query={feed}
        header={followed || undefined}
        emptyMessage="The channels you follow have not published any videos yet."
        alsoRefresh={() => channels.refetch()}
      />
    </>
  )
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: 'center', paddingVertical: 48, paddingHorizontal: 24 },
  message: { fontSize: 16, color: colors.text, textAlign: 'center' },
  hint: { marginTop: 8, fontSize: 14, color: colors.muted, textAlign: 'center' },
  link: { marginTop: 16, fontSize: 15, color: colors.link },
  button: { marginTop: 16, borderRadius: 6, backgroundColor: colors.text, paddingHorizontal: 18, paddingVertical: 10 },
  buttonText: { color: '#ffffff', fontSize: 15, fontWeight: '600' },
  channels: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, padding: 16 },
  channel: { overflow: 'hidden', borderRadius: 999, backgroundColor: colors.faint, paddingHorizontal: 12, paddingVertical: 5, fontSize: 13, color: colors.text },
})
