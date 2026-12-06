// Shapes of the API's JSON responses (see backend/app/schemas/).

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
  is_admin: boolean
  /** Slug of the channel this user owns, if any. */
  channel_slug: string | null
}

export type LikeResult = {
  like_count: number
  liked: boolean
}

export type SubscriptionResult = {
  subscriber_count: number
  subscribed: boolean
}

// --- Studio: what a creator sees of their own things ----------------------

export type MyChannel = {
  slug: string
  name: string
  bio: string | null
  avatar_url: string | null
  subscriber_count: number
  /** False until an admin approves the channel; it is hidden publicly until then. */
  is_approved: boolean
  created_at: string
}

export type MyProject = {
  slug: string
  name: string
  description: string | null
  url: string | null
  repo_url: string | null
  created_at: string
}

export type MyVideo = {
  id: number
  youtube_id: string
  title: string
  description: string | null
  thumbnail_url: string | null
  episode_number: number | null
  highlight_start_seconds: number | null
  view_count: number
  like_count: number
  published_at: string
  project: ProjectSummary | null
}

// --- Admin ------------------------------------------------------------------

export type AdminChannel = {
  id: number
  slug: string
  name: string
  bio: string | null
  avatar_url: string | null
  is_approved: boolean
  subscriber_count: number
  created_at: string
  owner_username: string
  video_count: number
}

export type AdminChannelDetail = {
  channel: AdminChannel
  projects: MyProject[]
  videos: MyVideo[]
}

/** One line of the audit log. */
export type AdminAction = {
  id: number
  /** null if the admin's account no longer exists. */
  admin_username: string | null
  action: string
  target_type: string
  target_id: number
  description: string
  created_at: string
}

export type ChannelStatus = 'pending' | 'approved' | 'all'
