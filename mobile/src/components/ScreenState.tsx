import { Link } from 'expo-router'
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native'
import { isNotFound } from '../api/client'
import { colors } from '../theme'

// What a screen shows instead of its content: loading, missing, or broken.

export function Loading() {
  return (
    <View style={styles.box}>
      <ActivityIndicator accessibilityLabel="Loading" />
    </View>
  )
}

export function NotFound() {
  return (
    <View style={styles.box}>
      <Text style={styles.title}>Not found</Text>
      <Text style={styles.message}>There is nothing at this address.</Text>
      <Link href="/" replace style={styles.link}>
        Back to the home screen
      </Link>
    </View>
  )
}

type ErrorStateProps = {
  error: unknown
  onRetry: () => void
}

/** What to show when a query failed: "Not found" for a missing thing,
 *  otherwise a message with a retry button. */
export function ErrorState({ error, onRetry }: ErrorStateProps) {
  if (isNotFound(error)) return <NotFound />
  return (
    <View style={styles.box} accessibilityRole="alert">
      <Text style={styles.title}>Something went wrong</Text>
      <Text style={styles.message}>We could not reach iReally.dev. Please try again.</Text>
      <Pressable style={styles.button} onPress={onRetry} accessibilityRole="button">
        <Text style={styles.buttonText}>Try again</Text>
      </Pressable>
    </View>
  )
}

export function EmptyMessage({ children }: { children: string }) {
  return (
    <View style={styles.box}>
      <Text style={styles.message}>{children}</Text>
    </View>
  )
}

const styles = StyleSheet.create({
  box: { alignItems: 'center', paddingVertical: 48, paddingHorizontal: 24 },
  title: { fontSize: 22, fontWeight: '700', color: colors.text },
  message: { marginTop: 8, fontSize: 15, color: colors.muted, textAlign: 'center' },
  link: { marginTop: 16, fontSize: 15, color: colors.link },
  button: {
    marginTop: 16,
    borderRadius: 6,
    backgroundColor: colors.text,
    paddingHorizontal: 18,
    paddingVertical: 10,
  },
  buttonText: { color: '#ffffff', fontSize: 15, fontWeight: '600' },
})
