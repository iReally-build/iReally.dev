import { get } from './client'
import type { ChannelSummary, Page, Video } from './types'

/** New videos from the channels the signed-in user subscribes to. */
export function listFeed(cursor?: string): Promise<Page<Video>> {
  return get<Page<Video>>('/me/feed', { cursor })
}

export function listSubscriptions(): Promise<ChannelSummary[]> {
  return get<ChannelSummary[]>('/me/subscriptions')
}
