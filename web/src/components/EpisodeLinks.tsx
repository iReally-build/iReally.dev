import { Link } from 'react-router'
import type { EpisodeLink } from '../api/types'

type EpisodeLinksProps = {
  previous: EpisodeLink | null
  next: EpisodeLink | null
}

/** "Previous" and "Next" links to the neighbouring videos of a series.
 *  Renders nothing when the video has neither. */
export default function EpisodeLinks({ previous, next }: EpisodeLinksProps) {
  if (!previous && !next) return null
  return (
    <nav aria-label="Episodes" className="mt-4 grid gap-3 sm:grid-cols-2">
      {/* The empty cell keeps "Next" in the right-hand column on the first episode. */}
      {previous ? <Episode label="← Previous" video={previous} /> : <span className="hidden sm:block" />}
      {next && <Episode label="Next →" video={next} alignRight />}
    </nav>
  )
}

function Episode({
  label,
  video,
  alignRight = false,
}: {
  label: string
  video: EpisodeLink
  alignRight?: boolean
}) {
  return (
    <Link
      to={`/watch/${video.id}`}
      className={`block rounded-lg border border-gray-200 p-3 hover:bg-gray-50 ${alignRight ? 'sm:text-right' : ''}`}
    >
      <span className="block text-xs font-semibold uppercase tracking-wide text-gray-500">
        {label}
      </span>
      <span className="mt-1 block text-sm font-medium text-gray-900">
        {video.episode_number !== null && `Episode ${video.episode_number} · `}
        {video.title}
      </span>
    </Link>
  )
}
