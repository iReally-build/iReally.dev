import { useEffect, useRef, useState } from 'react'
import { linkedInHref, mailtoHref, shareMessage, smsHref } from '../share'

type ShareButtonProps = {
  /** What is being shared, in words: a video, project or channel name. */
  title: string
  /** The address to share. */
  url: string
  /** Which edge of the button the menu lines up with. */
  align?: 'left' | 'right'
}

const BUTTON =
  'flex items-center gap-2 rounded-full border border-gray-300 bg-white px-4 py-1.5 text-sm hover:bg-gray-100'
const ITEM = 'block w-full px-4 py-2 text-left text-sm hover:bg-gray-100 focus:bg-gray-100 focus:outline-none'

/** Phones and tablets have a share sheet that already lists the owner's
 *  apps and contacts. Laptops often have navigator.share too, but there
 *  our own menu is the clearer choice, so also ask for a touch screen. */
function hasShareSheet(): boolean {
  return typeof navigator.share === 'function' && window.matchMedia('(pointer: coarse)').matches
}

/** "Share": the phone's own share sheet where there is one, otherwise a
 *  small menu with text message, email, LinkedIn and copy link. */
export default function ShareButton({ title, url, align = 'left' }: ShareButtonProps) {
  const [open, setOpen] = useState(false)
  // What the button says for two seconds after "Copy link".
  const [notice, setNotice] = useState<string | null>(null)
  const boxRef = useRef<HTMLDivElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)

  // While the menu is open: Escape or a press anywhere else closes it.
  useEffect(() => {
    if (!open) return
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== 'Escape') return
      setOpen(false)
      // Keyboard users carry on from the button, not from the top of the page.
      buttonRef.current?.focus()
    }
    function onPointerDown(event: PointerEvent) {
      if (!boxRef.current?.contains(event.target as Node)) setOpen(false)
    }
    document.addEventListener('keydown', onKeyDown)
    document.addEventListener('pointerdown', onPointerDown)
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.removeEventListener('pointerdown', onPointerDown)
    }
  }, [open])

  // Put the button's usual label back two seconds after a notice.
  useEffect(() => {
    if (notice === null) return
    const timer = window.setTimeout(() => setNotice(null), 2000)
    return () => window.clearTimeout(timer)
  }, [notice])

  function handleClick() {
    if (hasShareSheet()) {
      // Rejects when the visitor closes the sheet without sharing: not an error.
      navigator.share({ title, url }).catch(() => {})
      return
    }
    setOpen(!open)
  }

  function copyLink() {
    setOpen(false)
    navigator.clipboard
      .writeText(url)
      .then(() => setNotice('Copied'))
      // Browsers refuse the clipboard on pages not served over HTTPS.
      .catch(() => setNotice('Could not copy'))
  }

  const message = shareMessage(title, url)
  return (
    <div ref={boxRef} className="relative">
      <button
        ref={buttonRef}
        type="button"
        className={BUTTON}
        onClick={handleClick}
        aria-haspopup="menu"
        aria-expanded={open}
        data-share-button
      >
        <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true"
          fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 15V3m0 0L8 7m4-4l4 4M5 12v7a2 2 0 002 2h10a2 2 0 002-2v-7" />
        </svg>
        {/* aria-live: a screen reader announces "Copied" when it appears. */}
        <span aria-live="polite">{notice ?? 'Share'}</span>
      </button>

      {open && (
        <div
          role="menu"
          aria-label={`Share ${title}`}
          className={`absolute z-10 mt-2 w-44 overflow-hidden rounded-lg border border-gray-200 bg-white py-1 shadow-lg ${align === 'right' ? 'right-0' : 'left-0'}`}
        >
          <a role="menuitem" className={ITEM} href={smsHref(message)} onClick={() => setOpen(false)}>
            Text message
          </a>
          <a
            role="menuitem"
            className={ITEM}
            href={mailtoHref(title, message)}
            onClick={() => setOpen(false)}
          >
            Email
          </a>
          <a
            role="menuitem"
            className={ITEM}
            href={linkedInHref(url)}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() => setOpen(false)}
          >
            LinkedIn
          </a>
          <button type="button" role="menuitem" className={ITEM} onClick={copyLink}>
            Copy link
          </button>
        </div>
      )}
    </div>
  )
}
