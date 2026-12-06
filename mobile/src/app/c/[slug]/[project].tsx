import { useQuery } from '@tanstack/react-query'
import { Link, Stack, useLocalSearchParams } from 'expo-router'
import { Linking, StyleSheet, Text, View } from 'react-native'
import { getProject } from '../../../api/channels'
import { EmptyMessage, ErrorState, Loading } from '../../../components/ScreenState'
import ShareButton from '../../../components/ShareButton'
import VideoList from '../../../components/VideoList'
import { projectShareUrl } from '../../../share'
import { colors } from '../../../theme'

/** A project: what it is, its links, and its videos in episode order. */
export default function Project() {
  const { slug, project: projectSlug } = useLocalSearchParams<{ slug: string; project: string }>()
  const query = useQuery({
    queryKey: ['channel', slug, 'project', projectSlug],
    queryFn: () => getProject(slug, projectSlug),
  })

  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />

  // The API already returns the videos in episode order.
  const { project, videos } = query.data
  const header = (
    <View style={styles.header}>
      <Text style={styles.by}>
        A project by{' '}
        <Link href={`/c/${project.channel.slug}`} style={styles.link}>
          {project.channel.name}
        </Link>
      </Text>
      <Text style={styles.name}>{project.name}</Text>
      {project.description && <Text style={styles.description}>{project.description}</Text>}
      <View style={styles.links}>
        <WebLink url={project.url} label="Website" />
        <WebLink url={project.repo_url} label="Source code" />
      </View>
      <View style={styles.share}>
        <ShareButton
          title={project.name}
          url={projectShareUrl(project.channel.slug, project.slug)}
        />
      </View>
    </View>
  )

  return (
    <>
      <Stack.Screen options={{ title: project.name }} />
      <VideoList
        videos={videos}
        header={header}
        empty={<EmptyMessage>No videos in this project yet.</EmptyMessage>}
        onRefresh={() => query.refetch()}
      />
    </>
  )
}

/** A link that opens in the phone's browser. Only http(s) addresses are
 *  shown: these URLs are typed in by creators, and other kinds of address
 *  could open other apps or do worse. */
function WebLink({ url, label }: { url: string | null; label: string }) {
  if (url === null || !/^https?:\/\//i.test(url)) return null
  return (
    <Text
      style={styles.link}
      accessibilityRole="link"
      // Opening can fail (no browser, odd address); that must not crash the app.
      onPress={() => Linking.openURL(url).catch(() => {})}
    >
      {label}
    </Text>
  )
}

const styles = StyleSheet.create({
  header: { padding: 16 },
  by: { fontSize: 13, color: colors.muted },
  name: { marginTop: 4, fontSize: 20, fontWeight: '700', color: colors.text },
  description: { marginTop: 8, fontSize: 14, lineHeight: 20, color: colors.text },
  links: { marginTop: 12, flexDirection: 'row', gap: 20 },
  link: { fontSize: 14, color: colors.link },
  share: { marginTop: 12 },
})
