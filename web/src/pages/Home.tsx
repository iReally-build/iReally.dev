import { useInfiniteQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router'
import type { VideoSort } from '../api/types'
import { listVideos } from '../api/videos'
import PagedVideoGrid from '../components/PagedVideoGrid'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const SORTS: { value: VideoSort; label: string }[] = [
  { value: 'popular', label: 'Popular' },
  { value: 'new', label: 'New' },
]

export default function Home() {
  // The sort lives in the URL (?sort=new) so it survives reloads and can be shared.
  const [searchParams] = useSearchParams()
  const sort: VideoSort = searchParams.get('sort') === 'new' ? 'new' : 'popular'
  useDocumentTitle(sort === 'new' ? 'New videos' : undefined)

  const videos = useInfiniteQuery({
    queryKey: ['videos', sort],
    queryFn: ({ pageParam }) => listVideos(sort, pageParam),
    initialPageParam: undefined as string | undefined,
    // Returning undefined tells TanStack Query there are no more pages.
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })

  return (
    <>
      <nav className="mb-6 flex gap-2" aria-label="Sort videos">
        {SORTS.map(({ value, label }) => (
          <Link
            key={value}
            to={value === 'popular' ? '/' : `/?sort=${value}`}
            aria-current={sort === value ? 'page' : undefined}
            className={
              sort === value
                ? 'rounded-full bg-gray-900 px-4 py-1.5 text-sm text-white'
                : 'rounded-full bg-gray-200 px-4 py-1.5 text-sm hover:bg-gray-300'
            }
          >
            {label}
          </Link>
        ))}
      </nav>
      <PagedVideoGrid query={videos} />
    </>
  )
}
