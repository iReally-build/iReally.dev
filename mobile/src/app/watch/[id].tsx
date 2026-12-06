import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, Stack, useLocalSearchParams } from 'expo-router'
import { useRef, useState } from 'react'
import { Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native'
import YoutubePlayer, { type YoutubeIframeRef } from 'react-native-youtube-iframe'
import type { VideoDetail } from '../../api/types'
import { getVideo, recordView } from '../../api/videos'
import EpisodeLinks from '../../components/EpisodeLinks'
import LikeButton from '../../components/LikeButton'
import { ErrorState, Loading } from '../../components/ScreenState'
import ShareButton from '../../components/ShareButton'
import SubscribeButton from '../../components/SubscribeButton'
import { formatTimestamp, formatViews } from '../../format'
import { videoShareUrl } from '../../share'
import { colors } from '../../theme'

/** One video: the player and what is known about the video. */
export default function Watch() {
  // `from` is set by a shared link: /watch/3?from=highlight
  const { id, from } = useLocalSearchParams<{ id: string; from?: string }>()
  const query = useQuery({ queryKey: ['video', id], queryFn: () => getVideo(id) })
  const { width } = useWindowDimensions()

  const playerRef = useRef<YoutubeIframeRef>(null)
  // Whether the player should be playing. It follows the player's own
  // state, so that setting it to true after a pause really is a change.
  const [playing, setPlaying] = useState(false)

  const queryClient = useQueryClient()
  // Which video this screen visit has already reported. Pausing and
  // resuming fires "playing" again, but one visit should ask the API once.
  const reportedId = useRef<number | null>(null)

  function handlePlay(video: VideoDetail) {
    if (reportedId.current === video.id) return
    reportedId.current = video.id
    recordView(video.id)
      .then((result) => {
        // Put the fresh count into the cached video, which re-renders the screen.
        queryClient.setQueryData<VideoDetail>(['video', id], (cached) =>
          cached && { ...cached, view_count: result.view_count },
        )
      })
      // Counting is best-effort: a failure must never disturb playback.
      .catch(() => {})
  }

  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />

  const video = query.data
  const highlight = video.highlight_start_seconds
  // A shared link (?from=highlight) opens on the best moment. Every other
  // visit starts at the beginning, so nobody following a series lands
  // mid-video. Without a highlight the parameter means nothing.
  const startsAtHighlight = highlight !== null && from === 'highlight'

  function seekTo(seconds: number) {
    playerRef.current?.seekTo(seconds, true)
    // A paused player stays paused after a seek; the viewer asked to watch.
    setPlaying(true)
  }

  return (
    <ScrollView style={styles.screen}>
      <Stack.Screen options={{ title: video.title }} />
      {/* The player is YouTube's own, inside a small web view. It takes the
          full width; 16:9 gives the height. */}
      <YoutubePlayer
        // key: a fresh player for each video. The start time is only read
        // when the player is built.
        key={video.id}
        ref={playerRef}
        videoId={video.youtube_id}
        height={(width * 9) / 16}
        play={playing}
        initialPlayerParams={{ start: startsAtHighlight ? highlight : 0 }}
        onChangeState={(state: string) => {
          if (state === 'playing') {
            setPlaying(true)
            handlePlay(video)
          }
          if (state === 'paused' || state === 'ended') setPlaying(false)
        }}
      />
      <View style={styles.body}>
        {highlight !== null && (
          <Pressable
            accessibilityRole="button"
            style={styles.highlightButton}
            onPress={() => seekTo(startsAtHighlight ? 0 : highlight)}
          >
            <Text style={styles.highlightLabel}>
              {startsAtHighlight
                ? 'Watch from the beginning'
                : `Jump to the highlight (${formatTimestamp(highlight)})`}
            </Text>
          </Pressable>
        )}
        <Text style={styles.title}>{video.title}</Text>
        <View style={styles.countsRow}>
          <Text style={styles.counts}>{formatViews(video.view_count)}</Text>
          <View style={styles.actions}>
            <ShareButton title={video.title} url={videoShareUrl(video)} />
            <LikeButton video={video} queryKey={['video', id]} />
          </View>
        </View>

        <View style={styles.source}>
          <Link href={`/c/${video.channel.slug}`} style={styles.channel}>
            {video.channel.name}
          </Link>
          <SubscribeButton slug={video.channel.slug} />
          {video.project && (
            <Text style={styles.project}>
              <Link href={`/c/${video.channel.slug}/${video.project.slug}`} style={styles.link}>
                {video.project.name}
              </Link>
              {video.episode_number !== null && ` · Episode ${video.episode_number}`}
            </Text>
          )}
        </View>

        <EpisodeLinks previous={video.previous_video} next={video.next_video} />

        {video.description && <Text style={styles.description}>{video.description}</Text>}
      </View>
    </ScrollView>
  )
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  body: { padding: 16 },
  highlightButton: {
    alignSelf: 'flex-start',
    marginBottom: 12,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.muted,
  },
  highlightLabel: { fontSize: 14, color: colors.text },
  title: { fontSize: 20, fontWeight: '700', color: colors.text },
  countsRow: {
    marginTop: 8,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  counts: { fontSize: 14, color: colors.muted },
  actions: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  source: {
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.muted,
    gap: 8,
  },
  channel: { fontSize: 16, fontWeight: '600', color: colors.text },
  project: { fontSize: 14, color: colors.muted },
  link: { color: colors.link },
  description: { marginTop: 16, fontSize: 15, lineHeight: 22, color: colors.text },
})
