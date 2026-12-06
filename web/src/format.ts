const compact = new Intl.NumberFormat('en', { notation: 'compact' })

/** "1 view", "24 views", "1.2K views" */
export function formatViews(count: number): string {
  return `${compact.format(count)} ${count === 1 ? 'view' : 'views'}`
}

const dateTime = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'short' })

/** "Dec 6, 2026, 10:42 AM" in the reader's own time zone. */
export function formatDateTime(iso: string): string {
  return dateTime.format(new Date(iso))
}

/** 272 -> "4:32", 3872 -> "1:04:32" */
export function formatTimestamp(totalSeconds: number): string {
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = String(totalSeconds % 60).padStart(2, '0')
  if (hours === 0) return `${minutes}:${seconds}`
  return `${hours}:${String(minutes).padStart(2, '0')}:${seconds}`
}

/** "272", "4:32" or "1:04:32" -> seconds. null when the text is not a valid time. */
export function parseTimestamp(text: string): number | null {
  const trimmed = text.trim()
  if (/^\d+$/.test(trimmed)) return Number(trimmed)

  // Optional hours, then minutes, then exactly two digits of seconds.
  const match = /^(?:(\d+):)?(\d+):(\d\d)$/.exec(trimmed)
  if (!match) return null
  const hours = Number(match[1] ?? 0)
  const minutes = Number(match[2])
  const seconds = Number(match[3])
  // "4:75" is not a time, and neither is "1:75:00".
  if (seconds > 59 || (match[1] !== undefined && minutes > 59)) return null
  return hours * 3600 + minutes * 60 + seconds
}
