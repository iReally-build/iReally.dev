import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import {
  addMyVideo,
  deleteMyVideo,
  listMyProjects,
  listMyVideos,
  updateMyVideo,
} from '../../api/studio'
import type { MyProject, MyVideo } from '../../api/types'
import { textOrNull, type FormErrors } from '../../formErrors'
import { formatTimestamp, formatViews, parseTimestamp } from '../../format'
import { useSaveAndRefresh } from '../../hooks/useSaveAndRefresh'
import { MY_PROJECTS_KEY, MY_VIDEOS_KEY } from '../../queryKeys'
import {
  DANGER_BUTTON,
  Field,
  FormMessage,
  INPUT,
  PLAIN_BUTTON,
  PRIMARY_BUTTON,
  Section,
} from './FormParts'

export default function VideosSection({ isApproved }: { isApproved: boolean }) {
  const videos = useInfiniteQuery({
    queryKey: MY_VIDEOS_KEY,
    queryFn: ({ pageParam }) => listMyVideos(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  })
  // Shares its request with ProjectsSection (same query key).
  const projects = useQuery({ queryKey: MY_PROJECTS_KEY, queryFn: listMyProjects })
  const [editingId, setEditingId] = useState<number | null>(null)

  const items = videos.data?.pages.flatMap((page) => page.items) ?? []
  return (
    <Section title="Videos">
      <AddVideoForm projects={projects.data ?? []} />

      {videos.isError && <p className="mt-4 text-sm text-red-700">Could not load your videos.</p>}
      {videos.isSuccess && items.length === 0 && (
        <p className="mt-4 text-sm text-gray-600">No videos yet. Add your first one above.</p>
      )}

      <ul className="mt-4 divide-y divide-gray-200">
        {items.map((video) => (
          <li key={video.id} className="py-3" data-video={video.id}>
            {editingId === video.id ? (
              <EditVideoForm
                video={video}
                projects={projects.data ?? []}
                onDone={() => setEditingId(null)}
              />
            ) : (
              <VideoRow
                video={video}
                isApproved={isApproved}
                onEdit={() => setEditingId(video.id)}
              />
            )}
          </li>
        ))}
      </ul>

      {videos.hasNextPage && (
        <button
          type="button"
          className={`${PLAIN_BUTTON} mt-4`}
          onClick={() => videos.fetchNextPage()}
          disabled={videos.isFetchingNextPage}
        >
          {videos.isFetchingNextPage ? 'Loading…' : 'Load more'}
        </button>
      )}
    </Section>
  )
}

type ProjectPickerProps = {
  projects: MyProject[]
  value: string
  onChange: (slug: string) => void
  errors: FormErrors
}

function ProjectPicker({ projects, value, onChange, errors }: ProjectPickerProps) {
  return (
    <Field label="Project (optional)" name="project_slug" errors={errors}>
      <select className={INPUT} value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">No project</option>
        {projects.map((project) => (
          <option key={project.slug} value={project.slug}>
            {project.name}
          </option>
        ))}
      </select>
    </Field>
  )
}

/** "" -> null, "3" -> 3. Anything else is left for the API to reject. */
function episodeOrNull(value: string): number | null {
  return value.trim() === '' ? null : Number(value)
}

// The API's limits for a highlight (see HighlightSeconds in the backend).
const MAX_HIGHLIGHT_SECONDS = 43200
const HIGHLIGHT_FIELD = 'highlight_start_seconds'

/** What the highlight box holds: seconds, null for an empty box, or the
 *  reason it cannot be saved. Checked here because the API takes plain
 *  seconds and could not explain what is wrong with "abc". */
function readHighlight(text: string): { seconds: number | null } | { error: string } {
  if (text.trim() === '') return { seconds: null }
  const seconds = parseTimestamp(text)
  if (seconds === null) return { error: 'Enter a time such as 4:32 or 1:04:32' }
  if (seconds < 1) return { error: 'Must be after the start of the video' }
  if (seconds > MAX_HIGHLIGHT_SECONDS) return { error: 'Must be 12 hours or less' }
  return { seconds }
}

type HighlightFieldProps = {
  value: string
  onChange: (text: string) => void
  /** The problem found by readHighlight, if any. */
  problem: string | null
  errors: FormErrors
}

function HighlightField({ value, onChange, problem, errors }: HighlightFieldProps) {
  // Our own check comes first; otherwise show what the API said about the field.
  const shown = problem ? { ...errors, fields: { ...errors.fields, [HIGHLIGHT_FIELD]: problem } } : errors
  return (
    <Field
      label="Highlight starts at (optional)"
      name={HIGHLIGHT_FIELD}
      errors={shown}
      hint="The best moment, for example 4:32"
    >
      <input
        className={INPUT}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="4:32"
        inputMode="numeric"
      />
    </Field>
  )
}

function AddVideoForm({ projects }: { projects: MyProject[] }) {
  const [url, setUrl] = useState('')
  const [projectSlug, setProjectSlug] = useState('')
  const [episode, setEpisode] = useState('')
  const [highlight, setHighlight] = useState('')
  const [highlightProblem, setHighlightProblem] = useState<string | null>(null)
  const [added, setAdded] = useState<MyVideo | null>(null)

  const add = useSaveAndRefresh(
    (highlightSeconds: number | null) =>
      addMyVideo({
        url,
        project_slug: projectSlug || null,
        episode_number: episodeOrNull(episode),
        description: null,
        highlight_start_seconds: highlightSeconds,
      }),
    (video) => {
      // Show what YouTube told us, and get the form ready for the next one.
      setAdded(video)
      setUrl('')
      setEpisode('')
      setHighlight('')
    },
  )

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setAdded(null)
    const read = readHighlight(highlight)
    setHighlightProblem('error' in read ? read.error : null)
    // A highlight we cannot read stops here: nothing is sent.
    if ('error' in read) return
    add.run(read.seconds)
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-xl space-y-3" aria-label="Add a video">
      <Field
        label="YouTube link"
        name="url"
        errors={add.errors}
        hint="The video must be Public or Unlisted on YouTube. Its title and thumbnail are fetched for you."
      >
        <input
          className={INPUT}
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          placeholder="https://youtu.be/…"
          required
        />
      </Field>
      <div className="grid gap-3 sm:grid-cols-2">
        <ProjectPicker
          projects={projects}
          value={projectSlug}
          onChange={setProjectSlug}
          errors={add.errors}
        />
        <Field label="Episode number (optional)" name="episode_number" errors={add.errors}>
          <input
            className={INPUT}
            type="number"
            min={1}
            max={9999}
            value={episode}
            onChange={(event) => setEpisode(event.target.value)}
          />
        </Field>
      </div>
      <HighlightField
        value={highlight}
        onChange={setHighlight}
        problem={highlightProblem}
        errors={add.errors}
      />
      <FormMessage errors={add.errors} />
      <button type="submit" className={PRIMARY_BUTTON} disabled={add.isSaving}>
        {add.isSaving ? 'Adding…' : 'Add video'}
      </button>

      {added && (
        <div className="flex items-center gap-3 rounded bg-green-50 p-3" data-added-video>
          {added.thumbnail_url && (
            <img src={added.thumbnail_url} alt="" className="h-14 rounded object-cover" />
          )}
          <p className="text-sm text-green-900">
            Added <span className="font-medium">{added.title}</span>
          </p>
        </div>
      )}
    </form>
  )
}

type VideoRowProps = {
  video: MyVideo
  isApproved: boolean
  onEdit: () => void
}

function VideoRow({ video, isApproved, onEdit }: VideoRowProps) {
  const remove = useSaveAndRefresh(() => deleteMyVideo(video.id))

  function handleDelete() {
    const question = `Delete "${video.title}" from iReally? Its views and likes here are deleted too. The video on YouTube is not touched.`
    if (window.confirm(question)) remove.run(undefined)
  }

  return (
    <div className="flex flex-wrap items-center gap-3">
      {video.thumbnail_url ? (
        <img src={video.thumbnail_url} alt="" className="h-14 w-24 rounded object-cover" />
      ) : (
        <div className="h-14 w-24 rounded bg-gray-200" />
      )}
      <div className="min-w-0 flex-1">
        {/* The public watch page only exists once the channel is approved. */}
        {isApproved ? (
          <Link to={`/watch/${video.id}`} className="font-medium hover:underline">
            {video.title}
          </Link>
        ) : (
          <p className="font-medium">{video.title}</p>
        )}
        <p className="text-xs text-gray-500">
          {video.project ? video.project.name : 'No project'}
          {video.episode_number !== null && ` · Episode ${video.episode_number}`}
          {' · '}
          {formatViews(video.view_count)}
          {video.highlight_start_seconds !== null &&
            ` · Highlight ${formatTimestamp(video.highlight_start_seconds)}`}
        </p>
      </div>
      <div className="flex gap-2">
        <button type="button" className={PLAIN_BUTTON} onClick={onEdit}>
          Edit
        </button>
        <button
          type="button"
          className={DANGER_BUTTON}
          onClick={handleDelete}
          disabled={remove.isSaving}
        >
          Delete
        </button>
      </div>
      <FormMessage errors={remove.errors} />
    </div>
  )
}

type EditVideoFormProps = {
  video: MyVideo
  projects: MyProject[]
  onDone: () => void
}

function EditVideoForm({ video, projects, onDone }: EditVideoFormProps) {
  const [title, setTitle] = useState(video.title)
  const [description, setDescription] = useState(video.description ?? '')
  const [projectSlug, setProjectSlug] = useState(video.project?.slug ?? '')
  const [episode, setEpisode] = useState(video.episode_number?.toString() ?? '')
  const [highlight, setHighlight] = useState(
    video.highlight_start_seconds === null ? '' : formatTimestamp(video.highlight_start_seconds),
  )
  const [highlightProblem, setHighlightProblem] = useState<string | null>(null)

  const save = useSaveAndRefresh(
    (highlightSeconds: number | null) =>
      updateMyVideo(video.id, {
        title,
        description: textOrNull(description),
        project_slug: projectSlug || null,
        episode_number: episodeOrNull(episode),
        // null clears the highlight.
        highlight_start_seconds: highlightSeconds,
      }),
    onDone,
  )

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const read = readHighlight(highlight)
    setHighlightProblem('error' in read ? read.error : null)
    if ('error' in read) return
    save.run(read.seconds)
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-xl space-y-3" aria-label={`Edit ${video.title}`}>
      <Field label="Title" name="title" errors={save.errors}>
        <input
          className={INPUT}
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          required
          maxLength={200}
        />
      </Field>
      <Field label="Description (optional)" name="description" errors={save.errors}>
        <textarea
          className={INPUT}
          rows={3}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          maxLength={2000}
        />
      </Field>
      <div className="grid gap-3 sm:grid-cols-2">
        <ProjectPicker
          projects={projects}
          value={projectSlug}
          onChange={setProjectSlug}
          errors={save.errors}
        />
        <Field label="Episode number (optional)" name="episode_number" errors={save.errors}>
          <input
            className={INPUT}
            type="number"
            min={1}
            max={9999}
            value={episode}
            onChange={(event) => setEpisode(event.target.value)}
          />
        </Field>
      </div>
      <HighlightField
        value={highlight}
        onChange={setHighlight}
        problem={highlightProblem}
        errors={save.errors}
      />
      <FormMessage errors={save.errors} />
      <div className="flex gap-2">
        <button type="submit" className={PRIMARY_BUTTON} disabled={save.isSaving}>
          {save.isSaving ? 'Saving…' : 'Save video'}
        </button>
        <button type="button" className={PLAIN_BUTTON} onClick={onDone}>
          Cancel
        </button>
      </div>
    </form>
  )
}
