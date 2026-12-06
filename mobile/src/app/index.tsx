import { useInfiniteQuery } from '@tanstack/react-query'
import { Link } from 'expo-router'
import { useState } from 'react'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import type { VideoSort } from '../api/types'
import { listVideos } from '../api/videos'
import PagedVideoList from '../components/PagedVideoList'
import { colors } from '../theme'

const SORTS: { value: VideoSort; label: string }[] = [
  { value: 'popular', label: 'Popular' },
  { value: 'new', label: 'New' },
]

/** The home feed. */
export default function Home() {
  const [sort, setSort] = useState<VideoSort>('popular')

  const videos = useInfiniteQuery({
    // The sort is part of the key, so each sort keeps its own loaded pages.
    queryKey: ['videos', sort],
    queryFn: ({ pageParam }) => listVideos(sort, pageParam),
    initialPageParam: undefined as string | undefined,
    // Returning undefined tells TanStack Query there are no more pages.
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })

  const sortSwitch = (
    <View style={styles.sorts} accessibilityRole="tablist">
      {SORTS.map(({ value, label }) => {
        const selected = sort === value
        return (
          <Pressable
            key={value}
            onPress={() => setSort(value)}
            style={[styles.sort, selected && styles.sortSelected]}
            accessibilityRole="tab"
            accessibilityState={{ selected }}
          >
            <Text style={[styles.sortText, selected && styles.sortTextSelected]}>{label}</Text>
          </Pressable>
        )
      })}
      <Link href="/subscriptions" style={styles.subscriptions}>
        Subscriptions
      </Link>
    </View>
  )

  return <PagedVideoList query={videos} header={sortSwitch} />
}

const styles = StyleSheet.create({
  sorts: { flexDirection: 'row', alignItems: 'center', gap: 8, padding: 16 },
  // marginLeft: 'auto' pushes this link to the right edge of the row.
  subscriptions: { marginLeft: 'auto', fontSize: 14, color: colors.link },
  sort: { borderRadius: 999, backgroundColor: colors.faint, paddingHorizontal: 16, paddingVertical: 7 },
  sortSelected: { backgroundColor: colors.text },
  sortText: { fontSize: 14, color: colors.text },
  sortTextSelected: { color: '#ffffff' },
})
