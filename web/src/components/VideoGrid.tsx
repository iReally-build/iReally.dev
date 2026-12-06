import type { Video } from '../api/types'
import VideoCard from './VideoCard'

type VideoGridProps = {
  videos: Video[]
  emptyMessage?: string
}

/** One column on phones, growing to four on wide screens. */
export default function VideoGrid({ videos, emptyMessage = 'No videos yet.' }: VideoGridProps) {
  if (videos.length === 0) {
    return <p className="py-12 text-center text-gray-500">{emptyMessage}</p>
  }
  return (
    <div className="grid grid-cols-1 gap-x-4 gap-y-8 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {videos.map((video) => (
        <VideoCard key={video.id} video={video} />
      ))}
    </div>
  )
}
