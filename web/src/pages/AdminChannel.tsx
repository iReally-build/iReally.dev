import { useQuery } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router'
import {
  approveChannel,
  deleteChannel,
  deleteVideo,
  getAdminChannel,
  unapproveChannel,
} from '../api/admin'
import type { AdminChannelDetail, MyVideo } from '../api/types'
import AdminOnly from '../components/AdminOnly'
import { ErrorState, Loading } from '../components/States'
import {
  DANGER_BUTTON,
  FormMessage,
  PLAIN_BUTTON,
  PRIMARY_BUTTON,
  Section,
} from '../components/studio/FormParts'
import { formatDateTime } from '../format'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { useSaveAndRefresh } from '../hooks/useSaveAndRefresh'
import { ADMIN_KEY } from '../queryKeys'

/** The review view: everything about one channel, approved or not. */
export default function AdminChannel() {
  return (
    <AdminOnly>
      <Review />
    </AdminOnly>
  )
}

function Review() {
  const { id = '' } = useParams()
  const query = useQuery({
    queryKey: [...ADMIN_KEY, 'channel', id],
    queryFn: () => getAdminChannel(id),
  })
  useDocumentTitle(query.data ? `Review ${query.data.channel.name}` : 'Admin')

  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />

  const { channel, projects, videos } = query.data
  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link to="/admin" className="text-sm text-blue-700 hover:underline">
        ← Back to admin
      </Link>

      <Section title="Channel">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold">{channel.name}</h1>
            <p className="mt-1 text-sm text-gray-600">
              <span className="font-mono">/c/{channel.slug}</span> · by {channel.owner_username} ·
              created {formatDateTime(channel.created_at)} · {channel.subscriber_count} subscribers
            </p>
            <p className="mt-2 text-sm" data-status>
              Status:{' '}
              {channel.is_approved ? (
                <span className="font-semibold text-green-700">Approved (public)</span>
              ) : (
                <span className="font-semibold text-amber-700">Pending (hidden)</span>
              )}
            </p>
            {channel.bio && <p className="mt-3 max-w-2xl whitespace-pre-line">{channel.bio}</p>}
            {channel.is_approved && (
              <Link
                to={`/c/${channel.slug}`}
                className="mt-2 inline-block text-sm text-blue-700 hover:underline"
              >
                View public page
              </Link>
            )}
          </div>
          <ChannelActions detail={query.data} />
        </div>
      </Section>

      <Section title={`Projects (${projects.length})`}>
        {projects.length === 0 ? (
          <p className="text-sm text-gray-600">No projects.</p>
        ) : (
          <ul className="space-y-3">
            {projects.map((project) => (
              <li key={project.slug} className="text-sm">
                <span className="font-medium">{project.name}</span>{' '}
                <span className="font-mono text-xs text-gray-500">{project.slug}</span>
                {project.description && <p className="text-gray-700">{project.description}</p>}
                {/* Shown as text, not links: an admin should see exactly
                    what was entered before deciding to follow it. */}
                {[project.url, project.repo_url].filter(Boolean).map((link) => (
                  <p key={link} className="break-all font-mono text-xs text-gray-500">
                    {link}
                  </p>
                ))}
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title={`Videos (${videos.length})`}>
        {videos.length === 0 ? (
          <p className="text-sm text-gray-600">No videos.</p>
        ) : (
          <ul className="divide-y divide-gray-200">
            {videos.map((video) => (
              <VideoRow key={video.id} video={video} />
            ))}
          </ul>
        )}
      </Section>
    </div>
  )
}

function ChannelActions({ detail }: { detail: AdminChannelDetail }) {
  const { channel, videos } = detail
  const navigate = useNavigate()
  const approval = useSaveAndRefresh(() =>
    channel.is_approved ? unapproveChannel(channel.id) : approveChannel(channel.id),
  )
  // After deleting, this page has nothing left to show.
  const remove = useSaveAndRefresh(
    () => deleteChannel(channel.id),
    () => navigate('/admin'),
  )
  const busy = approval.isSaving || remove.isSaving

  function handleDelete() {
    const question =
      `Delete the channel "${channel.name}" (/c/${channel.slug})?\n\n` +
      `This permanently deletes its ${videos.length} video(s), its projects, and all their ` +
      `likes, views and subscriptions. The owner's account (${channel.owner_username}) is kept.`
    if (window.confirm(question)) remove.run(undefined)
  }

  return (
    <div className="flex flex-col items-end gap-2">
      <div className="flex gap-2">
        <button
          type="button"
          className={channel.is_approved ? PLAIN_BUTTON : PRIMARY_BUTTON}
          onClick={() => approval.run(undefined)}
          disabled={busy}
          data-approval-button
        >
          {channel.is_approved ? 'Unapprove (hide)' : 'Approve'}
        </button>
        <button type="button" className={DANGER_BUTTON} onClick={handleDelete} disabled={busy}>
          Delete channel
        </button>
      </div>
      <FormMessage errors={approval.errors} />
      <FormMessage errors={remove.errors} />
    </div>
  )
}

function VideoRow({ video }: { video: MyVideo }) {
  const remove = useSaveAndRefresh(() => deleteVideo(video.id))

  function handleRemove() {
    const question =
      `Remove the video "${video.title}" from iReally?\n\n` +
      'Its views and likes here are deleted too. The video on YouTube is not touched.'
    if (window.confirm(question)) remove.run(undefined)
  }

  return (
    <li className="flex flex-wrap items-center gap-3 py-3" data-video={video.id}>
      {video.thumbnail_url ? (
        <img src={video.thumbnail_url} alt="" className="h-14 w-24 rounded object-cover" />
      ) : (
        <div className="h-14 w-24 rounded bg-gray-200" />
      )}
      <div className="min-w-0 flex-1">
        <p className="font-medium">{video.title}</p>
        <p className="text-xs text-gray-500">
          {video.project ? video.project.name : 'No project'}
          {video.episode_number !== null && ` · Episode ${video.episode_number}`}
          {' · '}
          {/* The video id only ever contains letters, digits, - and _. */}
          <a
            href={`https://www.youtube.com/watch?v=${video.youtube_id}`}
            target="_blank"
            rel="noreferrer"
            className="text-blue-700 hover:underline"
          >
            Watch on YouTube
          </a>
        </p>
        {video.description && (
          <p className="mt-1 line-clamp-2 text-sm text-gray-700">{video.description}</p>
        )}
      </div>
      <button
        type="button"
        className={DANGER_BUTTON}
        onClick={handleRemove}
        disabled={remove.isSaving}
      >
        Remove
      </button>
      <FormMessage errors={remove.errors} />
    </li>
  )
}
