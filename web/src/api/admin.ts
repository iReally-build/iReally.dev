import { del, get, post } from './client'
import type { AdminAction, AdminChannel, AdminChannelDetail, ChannelStatus, Page } from './types'

// Admin routes. The API answers 403 to anyone who is not an admin.

export function listAdminChannels(
  status: ChannelStatus,
  cursor?: string,
): Promise<Page<AdminChannel>> {
  return get<Page<AdminChannel>>('/admin/channels', { status, cursor })
}

export function getAdminChannel(id: string): Promise<AdminChannelDetail> {
  return get<AdminChannelDetail>(`/admin/channels/${encodeURIComponent(id)}`)
}

export function approveChannel(id: number): Promise<AdminChannelDetail> {
  return post<AdminChannelDetail>(`/admin/channels/${id}/approve`)
}

/** Hides the channel and its videos again; nothing is deleted. */
export function unapproveChannel(id: number): Promise<AdminChannelDetail> {
  return post<AdminChannelDetail>(`/admin/channels/${id}/unapprove`)
}

export function deleteChannel(id: number): Promise<void> {
  return del<void>(`/admin/channels/${id}`)
}

export function deleteVideo(id: number): Promise<void> {
  return del<void>(`/admin/videos/${id}`)
}

export function listAdminActions(cursor?: string): Promise<Page<AdminAction>> {
  return get<Page<AdminAction>>('/admin/actions', { cursor })
}
