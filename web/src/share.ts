// Addresses for sharing a page: where it lives, and the links that hand it
// to a text message, an email or LinkedIn. All pure functions.

import type { Video } from './api/types'

/** The watch page. A video with a highlight is shared so that it opens on
 *  the highlight: the person receiving it sees the best moment first. */
export function videoShareUrl(video: Pick<Video, 'id' | 'highlight_start_seconds'>): string {
  const page = `${window.location.origin}/watch/${video.id}`
  return video.highlight_start_seconds === null ? page : `${page}?from=highlight`
}

export function projectShareUrl(channelSlug: string, projectSlug: string): string {
  return `${channelShareUrl(channelSlug)}/${encodeURIComponent(projectSlug)}`
}

export function channelShareUrl(slug: string): string {
  return `${window.location.origin}/c/${encodeURIComponent(slug)}`
}

/** What a text message or an email says: the title, then the address. */
export function shareMessage(title: string, url: string): string {
  return `${title}\n${url}`
}

// encodeURIComponent everywhere below: a title may hold "&", "?" or "#",
// which would otherwise cut the address short or start a new parameter.

/** Opens the device's messaging app with the text filled in. */
export function smsHref(text: string): string {
  // "?&body=" looks odd but is the one form both iOS and Android accept.
  return `sms:?&body=${encodeURIComponent(text)}`
}

/** Opens the device's mail app with subject and body filled in. */
export function mailtoHref(subject: string, body: string): string {
  // Email wants line breaks as CR LF.
  const lines = body.replace(/\r?\n/g, '\r\n')
  return `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(lines)}`
}

/** LinkedIn's own share page. It builds the preview from the address. */
export function linkedInHref(url: string): string {
  return `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`
}
