# Feature 15 — Previous / next episode

## Goal
Someone watching one video of a series can step to the episode before or after it without
leaving the watch page, on the website and in the phone app.

## Scope
Backend (`backend/`)
- `GET /api/v1/videos/{id}` gains two fields, `previous_video` and `next_video`. Each is `null`
  or `{"id", "title", "episode_number", "thumbnail_url"}`.
- "Previous" and "next" are the video's neighbours in its project, in exactly the order the
  project page uses (episode number, lowest first, videos without a number last; then publish
  time; then id). That order lives in one place in `app/services/videos.py` and both the
  project page and this feature use it.
- Both are `null` for a video with no project. `previous_video` is `null` for the first video
  of a project and `next_video` is `null` for the last.
- Only the single-video route gains the fields. The lists (home feed, channel, project,
  subscriptions feed, Studio) stay as they are, so they need no extra queries.
- No schema change, so no migration.
- Tests: first, middle and last video of a project; a video with no project; a project with
  one video; videos without episode numbers coming last; two videos sharing an episode number
  (each must still have distinct neighbours, with no loop); neighbours matching the project
  page's order; neighbours never coming from another project.

Web (`web/`)
- `src/api/types.ts`: the type for one video gains `previous_video` and `next_video`.
- Watch page: under the player, next to the existing project link, a "Previous" and a "Next"
  link. Each shows the neighbour's episode number (when it has one) and title, and leads to
  its watch page. A side with no neighbour shows nothing. A video with no project shows
  neither.
- Following a link must show the new video and count its own view when playback starts, just
  like opening that watch page directly.

Mobile (`mobile/`)
- `src/api/types.ts`: the same two fields.
- Watch screen: the same two links under the player, opening the neighbour's watch screen.

## Out of scope
Playing the next episode automatically when a video ends, a full episode list on the watch
page, a "continue watching" marker or any record of what a viewer has seen, changing the order
of any list (home, channel, subscriptions, project), reordering episodes by drag and drop,
links between different projects.

## Acceptance checks
- On the live data shape — a project with episodes 1 and 2 — the watch page for episode 2
  shows "Previous" pointing at episode 1 and no "Next"; episode 1 shows "Next" pointing at
  episode 2 and no "Previous".
- In a project with three or more videos, clicking "Next" repeatedly from the first video
  visits every video once, in the same order as the project page, and ends on the last;
  "Previous" walks back the same way.
- A video with no project shows neither link, and `curl /api/v1/videos/<id>` returns `null`
  for both fields.
- After clicking "Next", the player shows the new video, the page title and address change,
  and starting playback raises that video's view count (not the previous one's).
- The home, channel, subscriptions and project lists return the same items in the same order
  as before this feature.
- Phone app: the watch screen shows the same links and they open the right video.
- `make test`, `make lint` and `npm run build` pass.
