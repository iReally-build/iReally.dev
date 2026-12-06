import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'
import { loginUrl } from '../api/auth'
import { listFeed, listSubscriptions } from '../api/me'
import PagedVideoGrid from '../components/PagedVideoGrid'
import { Loading } from '../components/States'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { FEED_KEY, SUBSCRIPTIONS_KEY } from '../queryKeys'

export default function Subscriptions() {
  useDocumentTitle('Subscriptions')
  const { user, isLoading } = useCurrentUser()
  const signedIn = Boolean(user)

  // `enabled` keeps these from running (and failing with 401) for visitors.
  const feed = useInfiniteQuery({
    queryKey: FEED_KEY,
    queryFn: ({ pageParam }) => listFeed(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
    enabled: signedIn,
  })
  const channels = useQuery({
    queryKey: SUBSCRIPTIONS_KEY,
    queryFn: listSubscriptions,
    enabled: signedIn,
  })

  if (isLoading) return <Loading />

  if (!user) {
    return (
      <div className="py-12 text-center">
        <h1 className="text-2xl font-bold">Subscriptions</h1>
        <p className="mt-2 text-gray-600">
          Sign in to follow channels and see their new videos here.
        </p>
        <a
          href={loginUrl}
          className="mt-4 inline-block rounded bg-gray-900 px-4 py-2 text-white hover:bg-gray-700"
        >
          Sign in with GitHub
        </a>
      </div>
    )
  }

  const followsNobody = channels.data?.length === 0
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Subscriptions</h1>

      {channels.data && channels.data.length > 0 && (
        <ul className="mb-6 flex flex-wrap gap-2" aria-label="Channels you follow">
          {channels.data.map((channel) => (
            <li key={channel.slug}>
              <Link
                to={`/c/${channel.slug}`}
                className="block rounded-full bg-gray-200 px-3 py-1 text-sm hover:bg-gray-300"
              >
                {channel.name}
              </Link>
            </li>
          ))}
        </ul>
      )}

      {followsNobody ? (
        <div className="py-12 text-center text-gray-600">
          <p>You are not following any channels yet.</p>
          <p className="mt-1">
            Press Subscribe on a channel or under a video, and its new videos will show up here.
          </p>
          <Link to="/" className="mt-4 inline-block text-blue-700 hover:underline">
            Find something to watch
          </Link>
        </div>
      ) : (
        <PagedVideoGrid
          query={feed}
          emptyMessage="The channels you follow have not published any videos yet."
        />
      )}
    </>
  )
}
