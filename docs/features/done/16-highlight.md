# Feature 16 — Highlight

## Goal
A creator marks the best moment of a video. A link shared with `?from=highlight` starts playback
at that moment, so the person who receives it sees the payoff first. Opening the watch page any
other way still starts at the beginning.

## First: update the plan
Before any code, edit `docs/plan.md`:
- Replace the "What it is" text with:
  "A site where developers who build in public keep their long-form videos and projects, and the
  best way to send someone what you built. Dane's crewone2 series is channel #1; other developers
  can open channels later."
- Add these rows to the Decisions table:
  | URLs | Existing addresses stay (`/watch/:id`, `/c/:slug`, `/c/:slug/:project`) | Links already shared keep working |
  | Highlight | Optional `highlight_start_seconds` per video. A shared link carries `?from=highlight` and starts there; the plain watch page starts at 0 and offers "Jump to the highlight" | Subscribers watching a series are not dropped mid-video |
  | Share buttons | `sms:`, `mailto:`, LinkedIn share URL, copy link; the phone's own share sheet where available | No third-party SDKs |
  | Reactions | No account needed; fixed set of reactions plus optional note (280 chars) and name; rate-limited by the same viewer hash as views | Lowest friction for the person who received the link. Likes stay for signed-in users. |
  | Notifications | Email to the creator through a transactional email service (Resend); address from GitHub login | Also the base for new-video emails later |
- In the Data model, add `highlight_start_seconds (nullable)` to the `videos` line.
- Add this milestone to the Roadmap, after Milestone D:
  Milestone E — Sharing
  - [ ] 16 Highlight: creator sets the best moment of a video in Studio; `?from=highlight` links start there; "Jump to the highlight" / "Watch from the beginning" on the watch page (web and app)
  - [ ] 17 Share button on video, project and channel pages: text message, email, LinkedIn, copy link; video shares use the highlight link (web and app)
  - [ ] 18 Ship Card: projects gain tagline, stack, building/shipped status; project page shows them above the episode timeline; "Mark as shipped" in Studio; project link preview uses the tagline
  - [ ] 19 Ship announcement: after adding a video or marking a project shipped, Studio offers ready-to-send text for a text message, an email and a LinkedIn post
  - [ ] 20 Reactions without an account: one tap plus optional note on video and project pages, rate limit, reaction inbox in Studio
  - [ ] 21 Email the creator when a reaction arrives (GitHub email, Resend)
- Replace the "Later" line with:
  "Later: generated preview images (title + stack on a card), search, tags, comments, new-video
  emails, RSS, time-decayed ranking, auto-play next episode, full episode list on the watch page."

## Scope
Backend (`backend/`)
- Migration `0006`: add `videos.highlight_start_seconds`, integer, nullable. No default: `NULL`
  means the creator has not set a highlight.
- `app/models/video.py`: the new column, with a one-line comment saying what it is.
- `app/schemas/studio.py`: a `HighlightSeconds` type (integer, 1 to 43200). `VideoCreate` and
  `VideoUpdate` accept optional `highlight_start_seconds`; `MyVideoOut` returns it. Sending
  `null` in a PATCH clears the highlight, the same way `episode_number` is cleared.
- `app/schemas/video.py`: `VideoOut` returns `highlight_start_seconds`, so every list and the
  single-video route carry it with no extra query.
- `app/services/studio.py`: store the value on create and update. No other logic.
- CLI (`app/cli.py`): the add-video command accepts an optional `--highlight` in seconds.
- Tests: create with and without a highlight; set, change and clear it by PATCH; 0, a negative
  number and a value above 43200 are rejected with a field error; the public video route and
  the feed return the field; another creator cannot change it (existing ownership rule).

Web (`web/`)
- `src/format.ts`: `formatTimestamp(seconds)` gives `4:32` or `1:04:32`, and
  `parseTimestamp(text)` turns `272`, `4:32` or `1:04:32` into seconds, or `null` when the text
  is not a valid time. Both are small pure functions.
- `src/api/types.ts`: `highlight_start_seconds: number | null` on the video types;
  the Studio create and update bodies accept it.
- Studio (`components/studio/VideosSection.tsx`): the add and edit forms gain a field
  "Highlight starts at (optional)", with the hint "The best moment, for example 4:32". An
  invalid time shows a field error and does not save. An empty field saves `null`. The video
  row shows "Highlight 4:32" when one is set.
- `components/YouTubePlayer.tsx`: a new optional prop `startSeconds`, passed to YouTube as the
  `start` player variable. The component also gives its parent a way to seek (a ref with
  `seekTo(seconds)`), without rebuilding the player.
- Watch page (`pages/Watch.tsx`):
  - Address has `?from=highlight` and the video has a highlight: the player starts at the
    highlight. Under the player: a button "Watch from the beginning", which seeks to 0.
  - Any other visit to a video with a highlight: the player starts at 0. Under the player: a
    button "Jump to the highlight (4:32)", which seeks there.
  - A video with no highlight: no button, and `?from=highlight` is ignored.
  - View counting is unchanged: one view when playback starts, wherever it starts.
- Previous / next episode links never carry `?from=highlight`.

Mobile (`mobile/`)
- `src/api/types.ts` and `src/format.ts`: the same field and `formatTimestamp`.
- Watch screen (`src/app/watch/[id].tsx`): the same two buttons and the same rules. The start
  time goes to the player through `initialPlayerParams`; seeking uses the player's ref. The
  screen reads `from` from its route parameters, so `/watch/3?from=highlight` works in the app.
- The app has no Studio, so there is nothing to add for setting a highlight.

## Out of scope
A share button or "copy highlight link" (feature 17). Checking the highlight against the
video's real length (oEmbed does not give the length). An end time or clips. More than one
highlight per video. Showing the highlight on video cards in lists. Changing link previews:
`/watch/3?from=highlight` already previews exactly like `/watch/3`, because Caddy passes only
the path to the API. Any change to view counting, likes or the feed order.

## Acceptance checks
- `make migrate` applies `0006`; downgrading one step removes the column.
- In Studio, saving a video with highlight `4:32` shows "Highlight 4:32" on its row, and
  `GET /api/v1/videos/<id>` returns `"highlight_start_seconds": 272`. Clearing the field and
  saving returns `null`.
- Typing `abc` or `0` in the highlight field shows an error and nothing is saved.
- `/watch/<id>?from=highlight` starts playback at 4:32 and shows "Watch from the beginning";
  pressing it plays from 0:00.
- `/watch/<id>` starts at 0:00 and shows "Jump to the highlight (4:32)"; pressing it plays
  from 4:32.
- A video with no highlight shows no button at either address.
- Playing from the highlight still adds one view, once.
- `curl https://localhost/watch/<id>?from=highlight` (in `make prod-local`) returns the same
  `og:title`, `og:image` and canonical URL as without the query.
- In the app, the watch screen shows the same buttons and both work (owner check on a phone).
- `make test`, `make lint`, `npm run build` (web) and the mobile type check pass.
