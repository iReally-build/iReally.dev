# Feature 04 — Web public pages

## Goal
A visitor can browse the site: a home feed of videos, a watch page that plays the YouTube embed, and channel and project pages.

## Scope
Web (`web/`)
- `src/api/`: types matching the API responses and one function per route (`listVideos`, `getVideo`, `getChannel`, `listChannelVideos`, `getProject`). `client.ts` throws an error that carries the HTTP status so pages can tell 404 from other failures.
- Shared pieces in `src/components/`: site layout (header with the iReally.dev name linking home), `VideoCard` (thumbnail, title, channel name, view count, linking to the watch page), `VideoGrid`, and loading / error / not-found states.
- Pages (React Router):
  - `/` — feed with a Popular / New switch (kept in the URL as `?sort=`), and a "Load more" button using `next_cursor` (TanStack `useInfiniteQuery`).
  - `/watch/:id` — YouTube embed (`youtube-nocookie.com/embed/<youtube_id>`, responsive 16:9), title, view count, channel link, and project link + episode number when present.
  - `/c/:slug` — channel name, bio, avatar, and its videos (newest first, "Load more").
  - `/c/:slug/:project` — project name, description, site and repo links, and its videos in episode order.
  - Any other path, and any 404 from the API, shows a "Not found" page.
- Each page sets `document.title`.
- Responsive grid: one column on phones up to four on wide screens.
- The health status moves off the home page (the API route stays).

## Out of scope
View counting, login, like and subscribe buttons, studio, admin, search, SEO/Open Graph tags, backend changes.

## Acceptance checks
- With a channel, a project and a few videos added through the CLI: the home page lists them, the Popular / New switch reorders them, and "Load more" appears only when there is another page.
- Clicking a card opens the watch page and the video plays; its channel and project links lead to pages listing the right videos, with project videos in episode order.
- `/watch/999999`, `/c/nope` and `/some/unknown/path/here` each show "Not found"; stopping the API shows an error state, not a blank page.
- `make lint` passes and `npm run build` succeeds with no TypeScript errors.
