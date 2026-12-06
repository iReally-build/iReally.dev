import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'
import { getVideo } from '../api/videos'
import { ErrorState, Loading } from '../components/States'
import { formatViews } from '../format'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

export default function Watch() {
  const { id = '' } = useParams()
  const query = useQuery({ queryKey: ['video', id], queryFn: () => getVideo(id) })
  useDocumentTitle(query.data?.title)

  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />

  const video = query.data
  return (
    <article className="mx-auto max-w-4xl">
      {/* youtube-nocookie.com is YouTube's privacy-enhanced embed: it sets
          no tracking cookies until the visitor presses play. */}
      <iframe
        className="aspect-video w-full rounded-lg bg-black"
        src={`https://www.youtube-nocookie.com/embed/${video.youtube_id}`}
        title={video.title}
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
        referrerPolicy="strict-origin-when-cross-origin"
        allowFullScreen
      />
      <h1 className="mt-4 text-2xl font-bold">{video.title}</h1>
      <p className="mt-1 text-sm text-gray-600">{formatViews(video.view_count)}</p>

      <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-gray-200 pt-4">
        <Link to={`/c/${video.channel.slug}`} className="font-semibold hover:underline">
          {video.channel.name}
        </Link>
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

      {video.description && (
        <p className="mt-4 whitespace-pre-line text-gray-800">{video.description}</p>
      )}
    </article>
  )
}
