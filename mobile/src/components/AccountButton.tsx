import { Pressable, StyleSheet, Text, View } from 'react-native'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { signOut, startSignIn } from '../signIn'
import { colors } from '../theme'

/** The right side of every screen's header: "Sign in", or who is signed in. */
export default function AccountButton() {
  const { user } = useCurrentUser()

  // Show nothing while checking, so "Sign in" does not flash for a moment
  // at people who are already signed in.
  if (user === undefined) return null

  if (user === null) {
    return (
      <Pressable onPress={() => void startSignIn()} accessibilityRole="button" hitSlop={8}>
        <Text style={styles.action}>Sign in</Text>
      </Pressable>
    )
  }

  return (
    <View style={styles.row}>
      <Text style={styles.username} numberOfLines={1}>
        {user.username}
      </Text>
      <Pressable onPress={() => void signOut()} accessibilityRole="button" hitSlop={8}>
        <Text style={styles.action}>Sign out</Text>
      </Pressable>
    </View>
  )
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  // A long username must not push the screen title out of the header.
  username: { maxWidth: 90, fontSize: 14, fontWeight: '600', color: colors.text },
  action: { fontSize: 14, color: colors.link },
})
