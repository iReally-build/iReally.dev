import { useInfiniteQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router'
import { listAdminActions, listAdminChannels } from '../api/admin'
import type { AdminAction, ChannelStatus } from '../api/types'
import AdminOnly from '../components/AdminOnly'
import { Loading } from '../components/States'
import { PLAIN_BUTTON } from '../components/studio/FormParts'
import { formatDateTime } from '../format'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { ADMIN_KEY } from '../queryKeys'

type Tab = 'pending' | 'approved' | 'activity'

export default function Admin() {
  useDocumentTitle('Admin')
  return (
    <AdminOnly>
      <AdminTabs />
    </AdminOnly>
  )
}

function AdminTabs() {
  // The tab lives in the URL (?tab=approved), like the sort on the home page.
  const [searchParams] = useSearchParams()
  const requested = searchParams.get('tab')
  const tab: Tab = requested === 'approved' || requested === 'activity' ? requested : 'pending'

  // Loaded here, not only inside the Pending tab, so the tab can show a count.
  const pending = useChannelList('pending')
  const pendingCount = pending.data?.pages.reduce((sum, page) => sum + page.items.length, 0)
  const pendingLabel =
    pendingCount === undefined ? 'Pending' : `Pending (${pendingCount}${pending.hasNextPage ? '+' : ''})`

  const tabs: { id: Tab; label: string }[] = [
    { id: 'pending', label: pendingLabel },
    { id: 'approved', label: 'Approved' },
    { id: 'activity', label: 'Activity' },
  ]
  return (
    <div className="mx-auto max-w-4xl">
      <h1 className="mb-4 text-2xl font-bold">Admin</h1>
      <nav className="mb-6 flex gap-2" aria-label="Admin sections">
        {tabs.map(({ id, label }) => (
          <Link
            key={id}
            to={id === 'pending' ? '/admin' : `/admin?tab=${id}`}
            aria-current={tab === id ? 'page' : undefined}
            className={
              tab === id
                ? 'rounded-full bg-gray-900 px-4 py-1.5 text-sm text-white'
                : 'rounded-full bg-gray-200 px-4 py-1.5 text-sm hover:bg-gray-300'
            }
          >
            {label}
          </Link>
        ))}
      </nav>

      {tab === 'pending' && (
        <ChannelList status="pending" emptyMessage="No channels are waiting for approval." />
      )}
      {tab === 'approved' && (
        <ChannelList status="approved" emptyMessage="No approved channels yet." />
      )}
      {tab === 'activity' && <Activity />}
    </div>
  )
}

function useChannelList(status: ChannelStatus) {
  return useInfiniteQuery({
    queryKey: [...ADMIN_KEY, 'channels', status],
    queryFn: ({ pageParam }) => listAdminChannels(status, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })
}

type LoadMoreProps = {
  query: { hasNextPage: boolean; isFetchingNextPage: boolean; fetchNextPage: () => unknown }
}

function LoadMore({ query }: LoadMoreProps) {
  if (!query.hasNextPage) return null
  return (
    <button
      type="button"
      className={`${PLAIN_BUTTON} mt-4`}
      onClick={() => query.fetchNextPage()}
      disabled={query.isFetchingNextPage}
    >
      {query.isFetchingNextPage ? 'Loading…' : 'Load more'}
    </button>
  )
}

function ChannelList({ status, emptyMessage }: { status: ChannelStatus; emptyMessage: string }) {
  const query = useChannelList(status)
  if (query.isPending) return <Loading />
  if (query.isError) return <p className="text-red-700">Could not load the channels.</p>

  const channels = query.data.pages.flatMap((page) => page.items)
  if (channels.length === 0) return <p className="py-8 text-center text-gray-600">{emptyMessage}</p>
  return (
    <>
      <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 bg-white">
        {channels.map((channel) => (
          <li key={channel.id} data-channel={channel.slug}>
            <Link
              to={`/admin/channels/${channel.id}`}
              className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 hover:bg-gray-50"
            >
              <span>
                <span className="font-medium">{channel.name}</span>{' '}
                <span className="font-mono text-xs text-gray-500">/c/{channel.slug}</span>
              </span>
              <span className="text-sm text-gray-600">
                by {channel.owner_username} · {channel.video_count}{' '}
                {channel.video_count === 1 ? 'video' : 'videos'} · created{' '}
                {formatDateTime(channel.created_at)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      <LoadMore query={query} />
    </>
  )
}

/** "approve_channel" -> "approved channel" */
const ACTION_LABELS: Record<string, string> = {
  approve_channel: 'approved channel',
  unapprove_channel: 'unapproved channel',
  delete_channel: 'deleted channel',
  delete_video: 'removed video',
}

function describe(action: AdminAction): string {
  const who = action.admin_username ?? 'a deleted account'
  const what = ACTION_LABELS[action.action] ?? action.action
  return `${who} ${what} "${action.description}"`
}

function Activity() {
  const query = useInfiniteQuery({
    queryKey: [...ADMIN_KEY, 'actions'],
    queryFn: ({ pageParam }) => listAdminActions(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })
  if (query.isPending) return <Loading />
  if (query.isError) return <p className="text-red-700">Could not load the activity log.</p>

  const actions = query.data.pages.flatMap((page) => page.items)
  if (actions.length === 0) {
    return <p className="py-8 text-center text-gray-600">Nothing has been done yet.</p>
  }
  return (
    <>
      <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 bg-white">
        {actions.map((action) => (
          <li
            key={action.id}
            className="flex flex-wrap justify-between gap-3 px-4 py-3 text-sm"
            data-action={action.action}
          >
            <span>{describe(action)}</span>
            <time dateTime={action.created_at} className="text-gray-500">
              {formatDateTime(action.created_at)}
            </time>
          </li>
        ))}
      </ul>
      <LoadMore query={query} />
    </>
  )
}
