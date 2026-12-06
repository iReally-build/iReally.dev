# Feature 17 — Share button

## Goal
One button on a video, a project and a channel sends it to someone: by text message, by email,
on LinkedIn, or as a copied link. A shared video opens on its highlight, so the person who
receives it sees the payoff first.

## Scope
No backend change: every link is built from data the pages already have.

Web (`web/`)
- `src/share.ts`: small pure functions.
  - `videoShareUrl(video)`: `<origin>/watch/<id>`, with `?from=highlight` added only when the
    video has a highlight. `projectShareUrl(channelSlug, projectSlug)` and
    `channelShareUrl(slug)` give the plain page addresses. The origin is `window.location.origin`.
  - `smsHref(text)`, `mailtoHref(subject, body)`, `linkedInHref(url)`: the three addresses,
    with every value passed through `encodeURIComponent`.
    LinkedIn: `https://www.linkedin.com/sharing/share-offsite/?url=<url>`.
- `components/ShareButton.tsx`: a "Share" button. Props: `title` and `url`.
  - Where the browser has `navigator.share` (phones), pressing it opens the phone's own share
    sheet with the title and the address.
  - Elsewhere it opens a small menu: "Text message", "Email", "LinkedIn", "Copy link".
    LinkedIn opens in a new tab (`rel="noopener noreferrer"`). "Copy link" uses
    `navigator.clipboard.writeText` and shows "Copied" for two seconds.
  - The menu closes on Escape, on a click outside it, and after a choice.
  - The message is the title, a line break, then the address. The email subject is the title.
- Watch page: the button next to Like, sharing `videoShareUrl(video)`.
- Project page and channel page: the button beside the heading, sharing that page's address.

Mobile (`mobile/`)
- `src/share.ts`: the same three address builders. The site address comes from a new
  `EXPO_PUBLIC_SITE_URL` (for example `https://ireally.dev`); add it to `.env.example` and to
  "Run the mobile app" in the README. Without it the button is not shown.
- `components/ShareButton.tsx`: a "Share" button that calls React Native's own
  `Share.share({ message })` with the title and the address. The phone's share sheet already
  offers Messages, Mail, LinkedIn and Copy, so the app needs no menu of its own.
- The same three places: watch screen, project screen, channel screen.

## Out of scope
Ready-to-send announcement text for creators (feature 19). Counting shares. Share buttons on
video cards in lists. Other networks (X, Facebook, WhatsApp). Generated preview images. Any
change to link previews or to what `?from=highlight` does (feature 16). Short links.

## Acceptance checks
- On the watch page of a video with a highlight, "Copy link" puts
  `<origin>/watch/<id>?from=highlight` on the clipboard; for a video without one, the address
  has no query.
- "Text message" and "Email" open the computer's own apps with the title and the address
  filled in; "LinkedIn" opens LinkedIn's share page for that address in a new tab.
- A title containing `&`, `?`, `#` and a line break arrives intact in the email and the text
  message.
- The project and channel buttons share `/c/<slug>/<project>` and `/c/<slug>`.
- The menu closes on Escape and on a click outside, and can be used with the keyboard alone.
- In a phone browser, the button opens the phone's share sheet instead of the menu.
- In the app, the button opens the share sheet with the title and address on all three
  screens; a shared video link opens on the highlight (owner check on a phone).
- `make test`, `make lint`, `npm run build` (web) and the mobile type check pass.
