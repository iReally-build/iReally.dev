import { useEffect, useRef, useState } from 'react'
import { loadYouTubeApi, PLAYING, type YouTubePlayer as Player } from '../youtube'

type YouTubePlayerProps = {
  youtubeId: string
  title: string
  /** Called every time playback starts or resumes. */
  onPlay: () => void
}

const FRAME = 'aspect-video w-full overflow-hidden rounded-lg bg-black'
// youtube-nocookie.com is YouTube's privacy-enhanced embed: it sets no
// tracking cookies until the visitor presses play.
const EMBED_HOST = 'https://www.youtube-nocookie.com'

/** The YouTube embed, created through the IFrame Player API so we can hear
 *  when playback starts (a plain <iframe> cannot tell us). */
export default function YouTubePlayer({ youtubeId, title, onPlay }: YouTubePlayerProps) {
  const frameRef = useRef<HTMLDivElement>(null)
  const [apiFailed, setApiFailed] = useState(false)

  // Keep the latest onPlay in a ref, so a new function from the parent on
  // every render does not tear down and rebuild the player.
  const onPlayRef = useRef(onPlay)
  useEffect(() => {
    onPlayRef.current = onPlay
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
          events: {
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
      player?.destroy()
      frame.replaceChildren()
    }
  }, [youtubeId, title])

  if (apiFailed) {
    // The API script was blocked or failed. Playing the video matters more
    // than counting the view, so fall back to a plain embed.
    return (
      <iframe
        className={FRAME}
        src={`${EMBED_HOST}/embed/${youtubeId}`}
        title={title}
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
        referrerPolicy="strict-origin-when-cross-origin"
        allowFullScreen
      />
    )
  }
  return <div ref={frameRef} className={FRAME} />
}
