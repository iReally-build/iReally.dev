import { Link } from 'react-router'
import type { Video } from '../api/types'
import { formatViews } from '../format'

export default function VideoCard({ video }: { video: Video }) {
  return (
    <article>
      <Link to={`/watch/${video.id}`} className="group block">
        {/* aspect-video keeps a 16:9 box even before the image loads. */}
        <div className="aspect-video overflow-hidden rounded-lg bg-gray-200">
          {video.thumbnail_url && (
            <img
              src={video.thumbnail_url}
              alt=""
              loading="lazy"
              className="h-full w-full object-cover transition group-hover:scale-105"
            />
          )}
        </div>
        <h3 className="mt-2 line-clamp-2 font-semibold group-hover:underline">{video.title}</h3>
      </Link>
      <p className="mt-1 text-sm text-gray-600">
        <Link to={`/c/${video.channel.slug}`} className="hover:underline">
          {video.channel.name}
        </Link>
        {' · '}
        {formatViews(video.view_count)}
      </p>
    </article>
  )
}
