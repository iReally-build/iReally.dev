import { del, get, post, put } from './client'
import type { LikeResult, Page, Video, VideoDetail, VideoSort, ViewResult } from './types'

export function listVideos(sort: VideoSort, cursor?: string): Promise<Page<Video>> {
  return get<Page<Video>>('/videos', { sort, cursor })
}

export function getVideo(id: string): Promise<VideoDetail> {
  return get<VideoDetail>(`/videos/${encodeURIComponent(id)}`)
}

/** Tell the API that playback started. It decides whether the view counts. */
export function recordView(id: number): Promise<ViewResult> {
  return post<ViewResult>(`/videos/${id}/view`)
}

export function likeVideo(id: number): Promise<LikeResult> {
  return put<LikeResult>(`/videos/${id}/like`)
}

export function unlikeVideo(id: number): Promise<LikeResult> {
  return del<LikeResult>(`/videos/${id}/like`)
}
