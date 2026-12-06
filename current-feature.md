# Feature 13 — Expo app: feed, watch, channel

## Goal
A phone app, running in Expo Go, where a visitor can browse the feed, open a channel or project, and watch a video. Read-only: no sign-in yet.

## Scope
Mobile (`mobile/`)
- New Expo project with TypeScript and Expo Router (file-based routes), TanStack Query for data. Keep dependencies few; prefer packages from the Expo SDK.
- `src/api/`: the only place that calls the API (same rule as the web app). `client.ts` with a `get()` helper reading `EXPO_PUBLIC_API_URL`; `types.ts` with the Video, Channel, Project and Page types (copied from `web/src/api/types.ts`, public fields only); one function per endpoint used.
- Screens:
  - Home: Popular / New switch, a list of video cards (thumbnail, title, channel name, views), loading more as you scroll, pull to refresh.
  - Watch: the YouTube player (`react-native-youtube-iframe`, which needs `react-native-webview`), title, view and like counts, channel name linking to the channel, project and episode when set, description. Records a view when playback starts, exactly like the web app (`POST /videos/{id}/view`, once per screen visit).
  - Channel: name, avatar, bio, subscriber count, and its videos (paged).
  - Project: name, description, links (opened in the phone's browser), and its videos in episode order.
- Loading, empty, error (with Retry) and "Not found" states on every screen.
- Deep links: the app scheme `ireally://` opens `watch/<id>`, `c/<slug>` and `c/<slug>/<project>`, matching the website's addresses.
- Small shared pieces: `VideoCard`, `formatCount` (same output as the web's), a screen-state component.

Backend (`backend/`)
- No new routes. If the app, running on a phone, cannot reach the API because of configuration (for example the dev server listening only on localhost), fix that in the Makefile or docs, not with new code paths.

Docs
- `README.md`: "Run the mobile app" — install, set `EXPO_PUBLIC_API_URL` to the computer's LAN address (a phone cannot reach `localhost`), `make mobile`, open in Expo Go; and how to point it at `https://ireally.dev/api/v1`.
- `Makefile`: `mobile` target. `.env.example`: `EXPO_PUBLIC_API_URL`.
- `make lint` also type-checks `mobile/`.

## Out of scope
Sign-in, likes, subscriptions and the subscriptions feed (feature 14); Studio and admin; push notifications; store builds (EAS), app icons and splash art beyond the Expo defaults; offline support; tablets and the web target of Expo.

## Acceptance checks
- `make mobile` starts Expo; the app opens in Expo Go (or the iOS simulator) against the local API and against production.
- Home lists videos, switches between Popular and New, loads the next page on scroll, and refreshes on pull.
- Tapping a video plays it; its view count goes up by one after playback starts, and not again when the same screen is replayed within 24 hours.
- Channel and project screens show the same content as the website's pages; an unknown channel shows "Not found".
- With the API stopped, every screen shows an error with a working Retry.
- `npx tsc --noEmit` in `mobile/`, `make test` and `make lint` pass.
