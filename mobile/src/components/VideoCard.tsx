import { Link } from 'expo-router'
import { Image, Pressable, StyleSheet, Text, View } from 'react-native'
import type { Video } from '../api/types'
import { formatViews } from '../format'
import { colors } from '../theme'

/** One video in a list. Tapping it opens the watch screen. */
export default function VideoCard({ video }: { video: Video }) {
  return (
    // asChild: the Link adds its navigation to the Pressable instead of
    // wrapping it in a text element.
    <Link href={`/watch/${video.id}`} asChild>
      <Pressable style={styles.card} accessibilityRole="link">
        {/* aspectRatio keeps a 16:9 box even before the image loads. */}
        <View style={styles.thumbnail}>
          {video.thumbnail_url && (
            <Image source={{ uri: video.thumbnail_url }} style={styles.image} resizeMode="cover" />
          )}
        </View>
        <Text style={styles.title} numberOfLines={2}>
          {video.title}
        </Text>
        <Text style={styles.details} numberOfLines={1}>
          {video.channel.name} · {formatViews(video.view_count)}
        </Text>
      </Pressable>
    </Link>
  )
}

const styles = StyleSheet.create({
  card: { paddingHorizontal: 16, paddingBottom: 24 },
  thumbnail: {
    aspectRatio: 16 / 9,
    borderRadius: 10,
    overflow: 'hidden',
    backgroundColor: colors.faint,
  },
  image: { width: '100%', height: '100%' },
  title: { marginTop: 8, fontSize: 16, fontWeight: '600', color: colors.text },
  details: { marginTop: 2, fontSize: 13, color: colors.muted },
})
