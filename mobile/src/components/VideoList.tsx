import type { ReactElement } from 'react'
import { useState } from 'react'
import { FlatList, RefreshControl, StyleSheet } from 'react-native'
import type { Video } from '../api/types'
import { colors } from '../theme'
import VideoCard from './VideoCard'

type VideoListProps = {
  videos: Video[]
  /** Shown above the videos and scrolls away with them. */
  header?: ReactElement
  /** Shown instead of the videos when there are none. */
  empty: ReactElement
  /** Shown below the last video. */
  footer?: ReactElement
  /** Pulling the list down calls this and shows a spinner until it is done. */
  onRefresh: () => Promise<unknown>
  /** Called when the reader gets near the end of the list. */
  onEndReached?: () => void
}

/** A scrolling list of video cards with pull-to-refresh. FlatList only
 *  creates the cards near the screen, so long lists stay fast. */
export default function VideoList(props: VideoListProps) {
  // Our own flag, not the query's "is fetching": the spinner should only
  // show for a pull, not for every refetch in the background.
  const [refreshing, setRefreshing] = useState(false)

  async function handleRefresh() {
    setRefreshing(true)
    try {
      await props.onRefresh()
    } finally {
      setRefreshing(false)
    }
  }

  return (
    <FlatList
      style={styles.list}
      data={props.videos}
      keyExtractor={(video) => String(video.id)}
      renderItem={({ item }) => <VideoCard video={item} />}
      ListHeaderComponent={props.header}
      ListEmptyComponent={props.empty}
      ListFooterComponent={props.footer}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />}
      onEndReached={props.onEndReached}
      // Start loading the next page half a screen before the end.
      onEndReachedThreshold={0.5}
    />
  )
}

const styles = StyleSheet.create({
  list: { flex: 1, backgroundColor: colors.background },
})
