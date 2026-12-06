// Addresses of the website's pages, for sharing them from the app.

import type { Video } from './api/types'

// The website's address, for example https://ireally.dev. Expo puts
// EXPO_PUBLIC_* variables into the app when it is bundled. Without it the
// app cannot know what address to share, so each function returns null
// and the Share button is not shown.
const SITE_URL = process.env.EXPO_PUBLIC_SITE_URL?.replace(/\/+$/, '') || null

/** The watch page. A video with a highlight is shared so that it opens on
 *  the highlight: the person receiving it sees the best moment first. */
export function videoShareUrl(video: Pick<Video, 'id' | 'highlight_start_seconds'>): string | null {
  if (SITE_URL === null) return null
  const page = `${SITE_URL}/watch/${video.id}`
  return video.highlight_start_seconds === null ? page : `${page}?from=highlight`
}

export function channelShareUrl(slug: string): string | null {
  return SITE_URL && `${SITE_URL}/c/${encodeURIComponent(slug)}`
}

export function projectShareUrl(channelSlug: string, projectSlug: string): string | null {
  const channel = channelShareUrl(channelSlug)
  return channel && `${channel}/${encodeURIComponent(projectSlug)}`
}
