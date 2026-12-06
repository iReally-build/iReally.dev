import { del, get, put } from './client'
import type { Channel, Page, ProjectWithVideos, SubscriptionResult, Video } from './types'

export function getChannel(slug: string): Promise<Channel> {
  return get<Channel>(`/channels/${encodeURIComponent(slug)}`)
}

export function listChannelVideos(slug: string, cursor?: string): Promise<Page<Video>> {
  return get<Page<Video>>(`/channels/${encodeURIComponent(slug)}/videos`, { cursor })
}

export function getProject(channelSlug: string, projectSlug: string): Promise<ProjectWithVideos> {
  const channel = encodeURIComponent(channelSlug)
  const project = encodeURIComponent(projectSlug)
  return get<ProjectWithVideos>(`/channels/${channel}/projects/${project}`)
}

export function subscribe(slug: string): Promise<SubscriptionResult> {
  return put<SubscriptionResult>(`/channels/${encodeURIComponent(slug)}/subscription`)
}

export function unsubscribe(slug: string): Promise<SubscriptionResult> {
  return del<SubscriptionResult>(`/channels/${encodeURIComponent(slug)}/subscription`)
}
