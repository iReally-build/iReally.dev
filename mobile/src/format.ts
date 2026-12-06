// The web app uses Intl.NumberFormat's compact notation for these. The
// JavaScript engine on phones (Hermes) does not support that everywhere,
// so the same output is produced by hand here.

const UNITS: [number, string][] = [
  [1e9, 'B'],
  [1e6, 'M'],
  [1e3, 'K'],
]

/** 950 -> "950", 1234 -> "1.2K", 12345 -> "12K", 1500000 -> "1.5M" */
export function formatCount(count: number): string {
  for (const [size, letter] of UNITS) {
    // Rounding can push a number up into the next unit (999,950 is "1M",
    // not "1000K"), so compare against the rounded-up boundary.
    if (count >= size - size / 2000) {
      const value = count / size
      // One decimal below 10 (1.2K), none from there on (12K, 123K).
      const rounded = value < 9.95 ? Math.round(value * 10) / 10 : Math.round(value)
      return `${rounded}${letter}`
    }
  }
  return String(count)
}

/** "1 view", "24 views", "1.2K views" */
export function formatViews(count: number): string {
  return `${formatCount(count)} ${count === 1 ? 'view' : 'views'}`
}

/** "1 subscriber", "24 subscribers" */
export function formatSubscribers(count: number): string {
  return `${formatCount(count)} ${count === 1 ? 'subscriber' : 'subscribers'}`
}

/** 272 -> "4:32", 3872 -> "1:04:32" */
export function formatTimestamp(totalSeconds: number): string {
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = String(totalSeconds % 60).padStart(2, '0')
  if (hours === 0) return `${minutes}:${seconds}`
  return `${hours}:${String(minutes).padStart(2, '0')}:${seconds}`
}
