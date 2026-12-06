// Shapes of the API's JSON responses (see backend/app/schemas/).
// Copied from web/src/api/types.ts: only what the app uses.

export type ChannelSummary = {
  slug: string
  name: string
  avatar_url: string | null
}

export type Channel = ChannelSummary & {
  bio: string | null
  subscriber_count: number
  /** Always false when nobody is signed in. */
  subscribed_by_me: boolean
  created_at: string
}

export type ProjectSummary = {
  slug: string
  name: string
}

export type Video = {
  id: number
  youtube_id: string
  title: string
  description: string | null
  thumbnail_url: string | null
  episode_number: number | null
  /** Seconds into the video where its best moment starts; null if none is set. */
  highlight_start_seconds: number | null
  view_count: number
  like_count: number
  /** Always false when nobody is signed in. */
  liked_by_me: boolean
  published_at: string
  channel: ChannelSummary
  project: ProjectSummary | null
}

/** Just enough of a neighbouring video to link to it. */
export type EpisodeLink = {
  id: number
  title: string
  episode_number: number | null
  thumbnail_url: string | null
}

/** What GET /videos/{id} returns: the video plus its neighbours in the
 *  project's watching order. Lists return plain Videos. */
export type VideoDetail = Video & {
  previous_video: EpisodeLink | null
  next_video: EpisodeLink | null
}

export type Project = {
  slug: string
  name: string
  description: string | null
  url: string | null
  repo_url: string | null
  created_at: string
  channel: ChannelSummary
}

export type ProjectWithVideos = {
  project: Project
  videos: Video[]
}

/** One page of a list; pass next_cursor back to get the following page. */
export type Page<T> = {
  items: T[]
  next_cursor: string | null
}

export type VideoSort = 'popular' | 'new'

export type ViewResult = {
  view_count: number
  /** False when this viewer already counted in the last 24 hours. */
  counted: boolean
}

export type CurrentUser = {
  id: number
  username: string
  display_name: string | null
  avatar_url: string | null
}

export type LikeResult = {
  like_count: number
  liked: boolean
}

export type SubscriptionResult = {
  subscriber_count: number
  subscribed: boolean
}
