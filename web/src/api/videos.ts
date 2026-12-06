import { get } from './client'
import type { Page, Video, VideoSort } from './types'

export function listVideos(sort: VideoSort, cursor?: string): Promise<Page<Video>> {
  return get<Page<Video>>('/videos', { sort, cursor })
}

export function getVideo(id: string): Promise<Video> {
  return get<Video>(`/videos/${encodeURIComponent(id)}`)
}
