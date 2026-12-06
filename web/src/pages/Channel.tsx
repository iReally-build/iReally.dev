import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router'
import { listChannelVideos } from '../api/channels'
import PagedVideoGrid from '../components/PagedVideoGrid'
import ShareButton from '../components/ShareButton'
import { ErrorState, Loading } from '../components/States'
import SubscribeButton from '../components/SubscribeButton'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { channelQueryOptions } from '../queryKeys'
import { channelShareUrl } from '../share'

export default function Channel() {
  const { slug = '' } = useParams()
  const channelQuery = useQuery(channelQueryOptions(slug))
  const videos = useInfiniteQuery({
    queryKey: ['channel', slug, 'videos'],
    queryFn: ({ pageParam }) => listChannelVideos(slug, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })
  useDocumentTitle(channelQuery.data?.name)

  if (channelQuery.isPending) return <Loading />
  if (channelQuery.isError) {
    return <ErrorState error={channelQuery.error} onRetry={() => channelQuery.refetch()} />
  }

  const channel = channelQuery.data
  return (
    <>
      <header className="mb-8 flex items-center gap-4">
        {channel.avatar_url ? (
          <img src={channel.avatar_url} alt="" className="h-20 w-20 rounded-full object-cover" />
        ) : (
          // No avatar yet: show the first letter of the name instead.
          <div
            aria-hidden="true"
            className="flex h-20 w-20 items-center justify-center rounded-full bg-gray-300 text-3xl font-bold text-gray-700"
          >
            {channel.name.charAt(0).toUpperCase()}
          </div>
        )}
        <div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <h1 className="text-2xl font-bold">{channel.name}</h1>
            <SubscribeButton slug={channel.slug} />
            <ShareButton title={channel.name} url={channelShareUrl(channel.slug)} />
          </div>
          {channel.bio && <p className="mt-1 max-w-2xl text-gray-700">{channel.bio}</p>}
        </div>
      </header>
      <PagedVideoGrid query={videos} />
    </>
  )
}
