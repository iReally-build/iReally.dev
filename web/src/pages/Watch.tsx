import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef } from 'react'
import { Link, useParams, useSearchParams } from 'react-router'
import type { VideoDetail } from '../api/types'
import { getVideo, recordView } from '../api/videos'
import EpisodeLinks from '../components/EpisodeLinks'
import LikeButton from '../components/LikeButton'
import ShareButton from '../components/ShareButton'
import { ErrorState, Loading } from '../components/States'
import SubscribeButton from '../components/SubscribeButton'
import YouTubePlayer, { type YouTubePlayerHandle } from '../components/YouTubePlayer'
import { formatTimestamp, formatViews } from '../format'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { videoShareUrl } from '../share'

export default function Watch() {
  const { id = '' } = useParams()
  const query = useQuery({ queryKey: ['video', id], queryFn: () => getVideo(id) })
  useDocumentTitle(query.data?.title)

  const [searchParams] = useSearchParams()
  const playerRef = useRef<YouTubePlayerHandle>(null)

  const queryClient = useQueryClient()
  // Which video this page visit has already reported. Pausing and resuming
  // fires "playing" again, but one visit should ask the API only once.
  const reportedId = useRef<number | null>(null)

  function handlePlay(video: VideoDetail) {
    if (reportedId.current === video.id) return
    reportedId.current = video.id
    recordView(video.id)
      .then((result) => {
        // Put the fresh count into the cached video, which re-renders the page.
        queryClient.setQueryData<VideoDetail>(['video', id], (cached) =>
          cached && { ...cached, view_count: result.view_count },
        )
      })
      // Counting is best-effort: a failure must never disturb playback.
      .catch(() => {})
  }

  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />

  const video = query.data
  const highlight = video.highlight_start_seconds
  // A shared link (?from=highlight) opens on the best moment. Every other
  // visit starts at the beginning, so nobody following a series lands
  // mid-video. Without a highlight the parameter means nothing.
  const startsAtHighlight = highlight !== null && searchParams.get('from') === 'highlight'
  return (
    <article className="mx-auto max-w-4xl">
      <YouTubePlayer
        // key: a fresh player for each video, so nothing carries over.
        key={video.id}
        ref={playerRef}
        youtubeId={video.youtube_id}
        title={video.title}
        startSeconds={startsAtHighlight ? highlight : 0}
        onPlay={() => handlePlay(video)}
      />
      {highlight !== null && (
        <button
          type="button"
          className="mt-3 rounded border border-gray-300 bg-white px-3 py-1.5 text-sm hover:bg-gray-100"
          onClick={() => playerRef.current?.seekTo(startsAtHighlight ? 0 : highlight)}
        >
          {startsAtHighlight
            ? 'Watch from the beginning'
            : `Jump to the highlight (${formatTimestamp(highlight)})`}
        </button>
      )}
      <h1 className="mt-4 text-2xl font-bold">{video.title}</h1>
      <div className="mt-2 flex items-center justify-between gap-4">
        <p className="text-sm text-gray-600">{formatViews(video.view_count)}</p>
        {/* items-start: Like can grow an error line below it; Share stays put. */}
        <div className="flex items-start gap-2">
          <ShareButton title={video.title} url={videoShareUrl(video)} align="right" />
          <LikeButton video={video} queryKey={['video', id]} />
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-gray-200 pt-4">
        <Link to={`/c/${video.channel.slug}`} className="font-semibold hover:underline">
          {video.channel.name}
        </Link>
        <SubscribeButton slug={video.channel.slug} />
        {video.project && (
          <p className="text-sm text-gray-700">
            <Link
              to={`/c/${video.channel.slug}/${video.project.slug}`}
              className="text-blue-700 hover:underline"
            >
              {video.project.name}
            </Link>
            {video.episode_number !== null && ` · Episode ${video.episode_number}`}
          </p>
        )}
      </div>

      <EpisodeLinks previous={video.previous_video} next={video.next_video} />

      {video.description && (
        <p className="mt-4 whitespace-pre-line text-gray-800">{video.description}</p>
      )}
    </article>
  )
}
