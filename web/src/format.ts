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
