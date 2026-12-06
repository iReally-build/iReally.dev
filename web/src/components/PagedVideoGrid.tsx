import type { InfiniteData, UseInfiniteQueryResult } from '@tanstack/react-query'
import type { Page, Video } from '../api/types'
import { ErrorState, Loading } from './States'
import VideoGrid from './VideoGrid'

type PagedVideoGridProps = {
  query: UseInfiniteQueryResult<InfiniteData<Page<Video>>>
  emptyMessage?: string
}

/** A grid fed by a paged query, with a "Load more" button while the API
 *  says there is another page. Used by the home feed and channel pages. */
export default function PagedVideoGrid({ query, emptyMessage }: PagedVideoGridProps) {
  if (query.isPending) return <Loading />
  if (query.isError && !query.data) {
    return <ErrorState error={query.error} onRetry={() => query.refetch()} />
  }

  // Each loaded page is one API response; show them as one list.
  const videos = query.data.pages.flatMap((page) => page.items)
  return (
    <>
      <VideoGrid videos={videos} emptyMessage={emptyMessage} />
      {query.isFetchNextPageError && (
        <p className="mt-6 text-center text-red-700" role="alert">
          Could not load more videos.
        </p>
      )}
      {query.hasNextPage && (
        <div className="mt-8 text-center">
          <button
            type="button"
            onClick={() => query.fetchNextPage()}
            disabled={query.isFetchingNextPage}
            className="rounded border border-gray-300 bg-white px-5 py-2 hover:bg-gray-100 disabled:opacity-50"
          >
            {query.isFetchingNextPage ? 'Loading…' : 'Load more'}
          </button>
        </div>
      )}
    </>
  )
}
