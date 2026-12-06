import { del, get, patch, post } from './client'
import type { MyChannel, MyProject, MyVideo, Page } from './types'

// The Studio: a creator managing their own channel, projects and videos.
// In updates, a field that is left out stays as it is; null clears it.

export type ChannelInput = {
  slug: string
  name: string
  bio: string | null
  avatar_url: string | null
}

export type ProjectInput = {
  slug: string
  name: string
  description: string | null
  url: string | null
  repo_url: string | null
}

export type VideoInput = {
  url: string
  project_slug: string | null
  episode_number: number | null
  description: string | null
  highlight_start_seconds: number | null
}

export type VideoChanges = {
  title: string
  description: string | null
  project_slug: string | null
  episode_number: number | null
  highlight_start_seconds: number | null
}

export function getMyChannel(): Promise<MyChannel> {
  return get<MyChannel>('/me/channel')
}

export function createMyChannel(input: ChannelInput): Promise<MyChannel> {
  return post<MyChannel>('/me/channel', input)
}

/** The slug cannot be changed, so it is not part of an update. */
export function updateMyChannel(changes: Omit<ChannelInput, 'slug'>): Promise<MyChannel> {
  return patch<MyChannel>('/me/channel', changes)
}

export function listMyProjects(): Promise<MyProject[]> {
  return get<MyProject[]>('/me/projects')
}

export function createMyProject(input: ProjectInput): Promise<MyProject> {
  return post<MyProject>('/me/projects', input)
}

export function updateMyProject(
  slug: string,
  changes: Omit<ProjectInput, 'slug'>,
): Promise<MyProject> {
  return patch<MyProject>(`/me/projects/${encodeURIComponent(slug)}`, changes)
}

export function deleteMyProject(slug: string): Promise<void> {
  return del<void>(`/me/projects/${encodeURIComponent(slug)}`)
}

export function listMyVideos(cursor?: string): Promise<Page<MyVideo>> {
  return get<Page<MyVideo>>('/me/videos', { cursor })
}

export function addMyVideo(input: VideoInput): Promise<MyVideo> {
  return post<MyVideo>('/me/videos', input)
}

export function updateMyVideo(id: number, changes: VideoChanges): Promise<MyVideo> {
  return patch<MyVideo>(`/me/videos/${id}`, changes)
}

export function deleteMyVideo(id: number): Promise<void> {
  return del<void>(`/me/videos/${id}`)
}
