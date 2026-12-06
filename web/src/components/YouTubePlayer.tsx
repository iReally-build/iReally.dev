import { useEffect, useImperativeHandle, useRef, useState, type Ref } from 'react'
import { loadYouTubeApi, PLAYING, type YouTubePlayer as Player } from '../youtube'

type YouTubePlayerProps = {
  youtubeId: string
  title: string
  /** Called every time playback starts or resumes. */
  onPlay: () => void
  /** Where playback begins, in seconds. Left out: the beginning. */
  startSeconds?: number
  /** Gives the parent a way to move playback (see YouTubePlayerHandle). */
  ref?: Ref<YouTubePlayerHandle>
}

/** What a parent can do with the player through its ref. */
export type YouTubePlayerHandle = {
  /** Jump to this second and play, without rebuilding the player. */
  seekTo: (seconds: number) => void
}

const FRAME = 'aspect-video w-full overflow-hidden rounded-lg bg-black'
// youtube-nocookie.com is YouTube's privacy-enhanced embed: it sets no
// tracking cookies until the visitor presses play.
const EMBED_HOST = 'https://www.youtube-nocookie.com'

/** The YouTube embed, created through the IFrame Player API so we can hear
 *  when playback starts (a plain <iframe> cannot tell us). */
export default function YouTubePlayer({
  youtubeId,
  title,
  onPlay,
  startSeconds = 0,
  ref,
}: YouTubePlayerProps) {
  const frameRef = useRef<HTMLDivElement>(null)
  const [apiFailed, setApiFailed] = useState(false)
  // The player, once YouTube says it is ready: its methods do not exist before.
  const playerRef = useRef<Player | null>(null)
  // Only used by the plain embed below, which can seek only by reloading.
  const [fallbackSeek, setFallbackSeek] = useState<number | null>(null)

  useImperativeHandle(ref, () => ({
    seekTo(seconds) {
      const player = playerRef.current
      if (player) {
        player.seekTo(seconds, true)
        // A paused player stays paused after a seek; the visitor asked to watch.
        player.playVideo()
      } else {
        setFallbackSeek(seconds)
      }
    },
  }))

  // Keep the latest onPlay in a ref, so a new function from the parent on
  // every render does not tear down and rebuild the player.
  const onPlayRef = useRef(onPlay)
  // The start time is kept the same way: it only matters at the moment the
  // player is built.
  const startRef = useRef(startSeconds)
  useEffect(() => {
    onPlayRef.current = onPlay
    startRef.current = startSeconds
  })

  useEffect(() => {
    const frame = frameRef.current
    if (!frame) return
    let player: Player | undefined
    let cancelled = false

    loadYouTubeApi()
      .then((api) => {
        if (cancelled) return
        // YouTube replaces the element we hand it with its own <iframe>.
        // Give it a throwaway <div> so it never replaces a node React owns.
        const target = document.createElement('div')
        frame.replaceChildren(target)
        player = new api.Player(target, {
          videoId: youtubeId,
          host: EMBED_HOST,
          width: '100%',
          height: '100%',
          playerVars: { start: startRef.current },
          events: {
            onReady: () => {
              if (!cancelled && player) playerRef.current = player
            },
            onStateChange: (event) => {
              if (event.data === PLAYING) onPlayRef.current()
            },
          },
        })
        frame.querySelector('iframe')?.setAttribute('title', title)
      })
      .catch(() => {
        if (!cancelled) setApiFailed(true)
      })

    return () => {
      cancelled = true
      playerRef.current = null
      player?.destroy()
      frame.replaceChildren()
    }
  }, [youtubeId, title])

  if (apiFailed) {
    // The API script was blocked or failed. Playing the video matters more
    // than counting the view, so fall back to a plain embed. A seek reloads
    // it at the new time, with autoplay so it carries on playing.
    const embedQuery =
      fallbackSeek === null ? `start=${startSeconds}` : `start=${fallbackSeek}&autoplay=1`
    return (
      <iframe
        className={FRAME}
        src={`${EMBED_HOST}/embed/${youtubeId}?${embedQuery}`}
        title={title}
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
        referrerPolicy="strict-origin-when-cross-origin"
        allowFullScreen
      />
    )
  }
  return <div ref={frameRef} className={FRAME} />
}
