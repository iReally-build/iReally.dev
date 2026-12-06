import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Stack } from 'expo-router'
import { StatusBar } from 'expo-status-bar'
import { ApiError } from '../api/client'
import { colors } from '../theme'

// Expo Router turns the files in this folder into screens:
//   index.tsx               -> /                     (home feed)
//   watch/[id].tsx          -> /watch/3
//   c/[slug]/index.tsx      -> /c/crewone2           (channel)
//   c/[slug]/[project].tsx  -> /c/crewone2/ireally   (project)
// The same paths as the website, so ireally://watch/3 opens that video.

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Retry once for network hiccups and server errors, but never for a
      // 4xx: asking again will not make a missing video appear.
      retry: (failureCount, error) =>
        failureCount < 1 && !(error instanceof ApiError && error.status < 500),
    },
  },
})

/** Wraps every screen: shared data cache, and a header with a back button. */
export default function RootLayout() {
  return (
    <QueryClientProvider client={queryClient}>
      <StatusBar style="dark" />
      <Stack
        screenOptions={{
          title: 'iReally.dev',
          headerBackButtonDisplayMode: 'minimal',
          contentStyle: { backgroundColor: colors.background },
        }}
      />
    </QueryClientProvider>
  )
}
