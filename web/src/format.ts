const compact = new Intl.NumberFormat('en', { notation: 'compact' })

/** "1 view", "24 views", "1.2K views" */
export function formatViews(count: number): string {
  return `${compact.format(count)} ${count === 1 ? 'view' : 'views'}`
}
