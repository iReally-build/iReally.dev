import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Stack, useLocalSearchParams } from 'expo-router'
import { Image, StyleSheet, Text, View } from 'react-native'
import { listChannelVideos } from '../../../api/channels'
import PagedVideoList from '../../../components/PagedVideoList'
import { ErrorState, Loading } from '../../../components/ScreenState'
import ShareButton from '../../../components/ShareButton'
import SubscribeButton from '../../../components/SubscribeButton'
import { channelQueryOptions } from '../../../queryClient'
import { channelShareUrl } from '../../../share'
import { colors } from '../../../theme'

/** A channel: who it is, and its videos, newest first. */
export default function Channel() {
  const { slug } = useLocalSearchParams<{ slug: string }>()
  const channelQuery = useQuery(channelQueryOptions(slug))
  const videos = useInfiniteQuery({
    queryKey: ['channel', slug, 'videos'],
    queryFn: ({ pageParam }) => listChannelVideos(slug, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })

  if (channelQuery.isPending) return <Loading />
  if (channelQuery.isError) {
    return <ErrorState error={channelQuery.error} onRetry={() => channelQuery.refetch()} />
  }

  const channel = channelQuery.data
  const header = (
    <View style={styles.header}>
      {channel.avatar_url ? (
        <Image source={{ uri: channel.avatar_url }} style={styles.avatar} />
      ) : (
        // No avatar yet: show the first letter of the name instead.
        <View style={[styles.avatar, styles.letterBox]}>
          <Text style={styles.letter}>{channel.name.charAt(0).toUpperCase()}</Text>
        </View>
      )}
      <View style={styles.about}>
        <Text style={styles.name}>{channel.name}</Text>
        {channel.bio && <Text style={styles.bio}>{channel.bio}</Text>}
        <View style={styles.subscribe}>
          <SubscribeButton slug={channel.slug} />
          <ShareButton title={channel.name} url={channelShareUrl(channel.slug)} />
        </View>
      </View>
    </View>
  )

  return (
    <>
      <Stack.Screen options={{ title: channel.name }} />
      <PagedVideoList query={videos} header={header} alsoRefresh={() => channelQuery.refetch()} />
    </>
  )
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', gap: 14, padding: 16 },
  avatar: { width: 64, height: 64, borderRadius: 32 },
  letterBox: { alignItems: 'center', justifyContent: 'center', backgroundColor: colors.faint },
  letter: { fontSize: 26, fontWeight: '700', color: colors.muted },
  // flex: 1 lets long text wrap instead of running off the screen.
  about: { flex: 1 },
  name: { fontSize: 20, fontWeight: '700', color: colors.text },
  subscribe: { marginTop: 10, gap: 10 },
  bio: { marginTop: 4, fontSize: 14, lineHeight: 20, color: colors.text },
})
