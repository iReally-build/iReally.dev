import { get } from './client'
import type { Channel, Page, ProjectWithVideos, Video } from './types'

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
