// A minimal loader and types for the YouTube IFrame Player API:
// https://developers.google.com/youtube/iframe_api_reference
// We only describe the few parts we use, instead of adding a dependency.

export type YouTubePlayer = {
  destroy(): void
  /** allowSeekAhead: true lets YouTube load a part it has not buffered yet. */
  seekTo(seconds: number, allowSeekAhead: boolean): void
  playVideo(): void
}

type PlayerOptions = {
  videoId: string
  host?: string
  width?: string
  height?: string
  /** `start`: the second at which playback begins. */
  playerVars?: { start?: number }
  events?: {
    onReady?: () => void
    onStateChange?: (event: { data: number }) => void
  }
}

type YouTubeApi = {
  Player: new (element: HTMLElement, options: PlayerOptions) => YouTubePlayer
}

declare global {
  interface Window {
    YT?: YouTubeApi
    onYouTubeIframeAPIReady?: () => void
  }
}

/** The state number YouTube reports when a video is playing. */
export const PLAYING = 1

let apiPromise: Promise<YouTubeApi> | undefined

/** Load YouTube's script once and resolve when its API is ready to use. */
export function loadYouTubeApi(): Promise<YouTubeApi> {
  apiPromise ??= new Promise<YouTubeApi>((resolve, reject) => {
    // YouTube calls this global function when the script has finished setting up.
    window.onYouTubeIframeAPIReady = () => resolve(window.YT!)

    const script = document.createElement('script')
    script.src = 'https://www.youtube.com/iframe_api'
    script.onerror = () => {
      apiPromise = undefined // allow another attempt on the next page visit
      script.remove()
      reject(new Error('Could not load the YouTube player API'))
    }
    document.head.append(script)
  })
  return apiPromise
}
