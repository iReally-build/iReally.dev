import { Pressable, Share, StyleSheet, Text } from 'react-native'
import { colors } from '../theme'

type ShareButtonProps = {
  /** What is being shared, in words: a video, project or channel name. */
  title: string
  /** The address to share; null when the app does not know the website's
   *  address (see share.ts), and then there is no button. */
  url: string | null
}

/** "Share": opens the phone's own share sheet, which already offers
 *  Messages, Mail, LinkedIn and Copy. The app needs no menu of its own. */
export default function ShareButton({ title, url }: ShareButtonProps) {
  if (url === null) return null
  const message = `${title}\n${url}`

  return (
    <Pressable
      // Sharing can fail or be cancelled; neither should disturb the screen.
      onPress={() => void Share.share({ message }).catch(() => {})}
      style={styles.button}
      accessibilityRole="button"
    >
      <Text style={styles.text}>Share</Text>
    </Pressable>
  )
}

const styles = StyleSheet.create({
  // The same quiet pill as "Subscribed".
  button: {
    alignSelf: 'flex-start',
    borderRadius: 999,
    borderWidth: 1,
    borderColor: colors.faint,
    backgroundColor: colors.card,
    paddingHorizontal: 16,
    paddingVertical: 7,
  },
  text: { fontSize: 14, color: colors.text },
})
