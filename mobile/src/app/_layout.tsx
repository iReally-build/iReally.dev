import { QueryClientProvider } from '@tanstack/react-query'
import { Stack } from 'expo-router'
import { StatusBar } from 'expo-status-bar'
import AccountButton from '../components/AccountButton'
import { queryClient } from '../queryClient'
import { colors } from '../theme'

// Expo Router turns the files in this folder into screens:
//   index.tsx               -> /                     (home feed)
//   watch/[id].tsx          -> /watch/3
//   c/[slug]/index.tsx      -> /c/crewone2           (channel)
//   c/[slug]/[project].tsx  -> /c/crewone2/ireally   (project)
//   subscriptions.tsx       -> /subscriptions
//   auth.tsx                -> /auth                 (return from GitHub sign-in)
// The same paths as the website, so ireally://watch/3 opens that video.

/** Wraps every screen: shared data cache, and a header with a back button
 *  and the account button. */
export default function RootLayout() {
  return (
    <QueryClientProvider client={queryClient}>
      <StatusBar style="dark" />
      <Stack
        screenOptions={{
          title: 'iReally.dev',
          headerBackButtonDisplayMode: 'minimal',
          headerRight: () => <AccountButton />,
          contentStyle: { backgroundColor: colors.background },
        }}
      />
    </QueryClientProvider>
  )
}
