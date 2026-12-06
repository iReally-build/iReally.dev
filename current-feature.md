# Feature 18 — Ship Card

## Goal
A project page opens with a card that says, at a glance, what the project is: a one-line
tagline, what it is built with, and whether it is still being built or has shipped. The same
tagline is what people see when the project link is shared.

## Scope
Backend (`backend/`)
- Migration `0007` on `projects`:
  - `tagline`, text, nullable.
  - `stack`, array of text, not null, default empty.
  - `status`, text, not null, default `building`; a check constraint allows only `building`
    and `shipped`.
  - `shipped_at`, timestamp with time zone, nullable.
- `app/models/project.py`: the four columns, each with a one-line comment.
- `app/schemas/studio.py`:
  - `Tagline`: text, at most 120 characters.
  - `Stack`: at most 8 items; each 1 to 30 characters after trimming; no duplicates (compared
    without regard to case); order kept.
  - `ProjectCreate` and `ProjectUpdate` accept `tagline`, `stack` and `status`;
    `MyProjectOut` returns them plus `shipped_at`.
- Public project output (`GET /channels/{slug}/projects/{slug}`) returns `tagline`, `stack`,
  `status` and `shipped_at`.
- `app/services/studio.py`: when `status` changes to `shipped`, set `shipped_at` to now; when
  it changes back to `building`, clear it. Saving `shipped` again keeps the first date.
- `app/services/pages.py`: the project page's description is the tagline when there is one;
  otherwise what it is today (the description, then the fallback sentence).
- CLI `create-project`: optional `--tagline` and `--stack` (comma-separated).
- Tests: create and update with each field; the stack limits; an unknown status is rejected
  with a field error; `shipped_at` is set, kept and cleared as described; the public route
  returns the fields; the page description prefers the tagline; another creator cannot change
  them.

Web (`web/`)
- `src/api/types.ts` and `src/api/studio.ts`: the new fields.
- Studio (`components/studio/ProjectsSection.tsx`):
  - The add and edit forms gain "Tagline (optional)", with the hint "One line: what it is and
    who it is for", and "Built with (optional)", comma-separated, with the hint "For example
    FastAPI, React, Postgres".
  - Each project row shows a "Building" or "Shipped" badge and a button: "Mark as shipped", or
    "Back to building" once shipped.
- `components/ShipCard.tsx`, shown on the project page above the videos: the tagline, the
  stack as small labels, the badge ("Building", or "Shipped" with the date), and the Website
  and Source code links, which move into the card. The project description stays below it.
  A project with no tagline and no stack still shows the badge and the links.

Mobile (`mobile/`)
- `src/api/types.ts`: the new fields.
- Project screen: the same card above the video list.

## Out of scope
Ready-to-send announcement text when a project ships (feature 19). Generated preview images.
Filtering or listing projects by stack or status. A shipped badge on video cards or on the
channel page. Screenshots or a logo for the project. More statuses than the two.

## Acceptance checks
- `make migrate` applies `0007`; existing projects become `building` with an empty stack;
  downgrading one step removes the four columns.
- In Studio, saving a project with a tagline and "FastAPI, React, Postgres" shows them on the
  project page as a card with three labels and a "Building" badge.
- "Mark as shipped" changes the badge to "Shipped" with today's date, in Studio and on the
  project page; "Back to building" undoes it.
- A ninth stack item, an item longer than 30 characters, and a tagline longer than 120
  characters each show a field error and nothing is saved.
- `curl https://localhost/c/<channel>/<project>` (in `make prod-local`) shows the tagline in
  `og:description`; a project without a tagline shows what it shows today.
- A project with nothing filled in still shows its badge and links, with no empty gaps.
- In the app, the project screen shows the same card (owner check on a phone).
- `make test`, `make lint`, `npm run build` (web) and the mobile type check pass.
