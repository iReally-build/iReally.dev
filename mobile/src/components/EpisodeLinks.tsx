import { Link } from 'expo-router'
import { StyleSheet, Text, View } from 'react-native'
import type { EpisodeLink } from '../api/types'
import { colors } from '../theme'

type EpisodeLinksProps = {
  previous: EpisodeLink | null
  next: EpisodeLink | null
}

/** "Previous" and "Next" links to the neighbouring videos of a series.
 *  Renders nothing when the video has neither. */
export default function EpisodeLinks({ previous, next }: EpisodeLinksProps) {
  if (!previous && !next) return null
  return (
    <View style={styles.links}>
      {previous && <Episode label="← Previous" video={previous} />}
      {next && <Episode label="Next →" video={next} />}
    </View>
  )
}

function Episode({ label, video }: { label: string; video: EpisodeLink }) {
  return (
    <Link href={`/watch/${video.id}`} style={styles.link}>
      <Text style={styles.label}>{label}</Text>
      {'\n'}
      <Text style={styles.title}>
        {video.episode_number !== null && `Episode ${video.episode_number} · `}
        {video.title}
      </Text>
    </Link>
  )
}

const styles = StyleSheet.create({
  links: { marginTop: 16, gap: 8 },
  link: {
    padding: 12,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.muted,
    borderRadius: 8,
  },
  label: { fontSize: 12, fontWeight: '600', color: colors.muted },
  title: { fontSize: 14, fontWeight: '500', color: colors.text },
})
