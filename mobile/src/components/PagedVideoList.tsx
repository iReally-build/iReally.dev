import type { InfiniteData, UseInfiniteQueryResult } from '@tanstack/react-query'
import type { ReactElement } from 'react'
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native'
import type { Page, Video } from '../api/types'
import { colors } from '../theme'
import { EmptyMessage, ErrorState, Loading } from './ScreenState'
import VideoList from './VideoList'

type PagedVideoListProps = {
  query: UseInfiniteQueryResult<InfiniteData<Page<Video>>>
  header?: ReactElement
  emptyMessage?: string
  /** Something else to reload on pull-to-refresh, besides the videos. */
  alsoRefresh?: () => Promise<unknown>
}

/** A video list fed by a paged query: it loads the next page as the reader
 *  nears the end. Used by the home feed and the channel screen. */
export default function PagedVideoList(props: PagedVideoListProps) {
  const { query, emptyMessage = 'No videos yet.' } = props
  // Each loaded page is one API response; show them as one list.
  const videos = query.data?.pages.flatMap((page) => page.items) ?? []

  let empty = <EmptyMessage>{emptyMessage}</EmptyMessage>
  if (query.isPending) empty = <Loading />
  else if (query.isError) empty = <ErrorState error={query.error} onRetry={() => query.refetch()} />

  function loadMore() {
    // After a failed page, wait for the reader to tap "Try again" instead
    // of asking again on every scroll movement.
    if (query.hasNextPage && !query.isFetchingNextPage && !query.isFetchNextPageError) {
      query.fetchNextPage()
    }
  }

  let footer: ReactElement | undefined
  if (query.isFetchingNextPage) {
    footer = <ActivityIndicator style={styles.footer} accessibilityLabel="Loading more" />
  } else if (query.isFetchNextPageError) {
    footer = (
      <View style={styles.footer} accessibilityRole="alert">
        <Text style={styles.error}>Could not load more videos.</Text>
        <Pressable onPress={() => query.fetchNextPage()} accessibilityRole="button">
          <Text style={styles.retry}>Try again</Text>
        </Pressable>
      </View>
    )
  }

  return (
    <VideoList
      videos={videos}
      header={props.header}
      empty={empty}
      footer={footer}
      onRefresh={() => Promise.all([query.refetch(), props.alsoRefresh?.()])}
      onEndReached={loadMore}
    />
  )
}

const styles = StyleSheet.create({
  footer: { alignItems: 'center', paddingBottom: 32 },
  error: { color: colors.danger, fontSize: 14 },
  retry: { marginTop: 8, color: colors.link, fontSize: 15 },
})
