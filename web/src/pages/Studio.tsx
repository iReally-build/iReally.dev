import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'
import { loginUrl } from '../api/auth'
import { ApiError } from '../api/client'
import { getMyChannel } from '../api/studio'
import { ErrorState, Loading } from '../components/States'
import ChannelForm from '../components/studio/ChannelForm'
import { Section } from '../components/studio/FormParts'
import ProjectsSection from '../components/studio/ProjectsSection'
import VideosSection from '../components/studio/VideosSection'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { MY_CHANNEL_KEY } from '../queryKeys'

export default function Studio() {
  useDocumentTitle('Studio')
  const { user, isLoading } = useCurrentUser()

  const channelQuery = useQuery({
    queryKey: MY_CHANNEL_KEY,
    // The API answers 404 when this user has no channel. Here that is a
    // normal state ("show the create form"), so turn it into null.
    queryFn: () =>
      getMyChannel().catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 404) return null
        throw error
      }),
    enabled: Boolean(user),
  })

  if (isLoading) return <Loading />

  if (!user) {
    return (
      <div className="py-12 text-center">
        <h1 className="text-2xl font-bold">Studio</h1>
        <p className="mt-2 text-gray-600">Sign in to create your channel and add your videos.</p>
        <a
          href={loginUrl}
          className="mt-4 inline-block rounded bg-gray-900 px-4 py-2 text-white hover:bg-gray-700"
        >
          Sign in with GitHub
        </a>
      </div>
    )
  }

  if (channelQuery.isPending) return <Loading />
  if (channelQuery.isError) {
    return <ErrorState error={channelQuery.error} onRetry={() => channelQuery.refetch()} />
  }

  const channel = channelQuery.data
  if (!channel) {
    return (
      <div className="mx-auto max-w-3xl space-y-6">
        <h1 className="text-2xl font-bold">Studio</h1>
        <Section title="Create your channel">
          <p className="mb-4 text-sm text-gray-600">
            A channel is your home on iReally: your projects and the long-form videos behind them.
            New channels are reviewed before they appear publicly.
          </p>
          <ChannelForm />
        </Section>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h1 className="text-2xl font-bold">Studio</h1>
        {channel.is_approved && (
          <Link to={`/c/${channel.slug}`} className="text-sm text-blue-700 hover:underline">
            View your public channel
          </Link>
        )}
      </div>

      {!channel.is_approved && (
        <p className="rounded border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900" role="status">
          <span className="font-semibold">Waiting for approval.</span> Your channel and its videos
          are not public yet. You can keep adding projects and videos; they appear on the site as
          soon as the channel is approved.
        </p>
      )}

      <Section title="Channel">
        <ChannelForm channel={channel} />
      </Section>
      <ProjectsSection />
      <VideosSection isApproved={channel.is_approved} />
    </div>
  )
}
