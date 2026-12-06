import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { createMyProject, deleteMyProject, listMyProjects, updateMyProject } from '../../api/studio'
import type { MyProject } from '../../api/types'
import { textOrNull } from '../../formErrors'
import { useSaveAndRefresh } from '../../hooks/useSaveAndRefresh'
import { MY_PROJECTS_KEY } from '../../queryKeys'
import {
  DANGER_BUTTON,
  Field,
  FormMessage,
  INPUT,
  PLAIN_BUTTON,
  PRIMARY_BUTTON,
  Section,
} from './FormParts'

export default function ProjectsSection() {
  const projects = useQuery({ queryKey: MY_PROJECTS_KEY, queryFn: listMyProjects })
  // Which row is being edited (by slug), or 'new' for the add form.
  const [editing, setEditing] = useState<string | null>(null)

  return (
    <Section title="Projects">
      {projects.isError && <p className="text-sm text-red-700">Could not load your projects.</p>}
      {projects.data?.length === 0 && editing !== 'new' && (
        <p className="mb-4 text-sm text-gray-600">
          No projects yet. A project groups the videos of one thing you are building.
        </p>
      )}

      <ul className="divide-y divide-gray-200">
        {projects.data?.map((project) => (
          <li key={project.slug} className="py-3" data-project={project.slug}>
            {editing === project.slug ? (
              <ProjectForm project={project} onDone={() => setEditing(null)} />
            ) : (
              <ProjectRow project={project} onEdit={() => setEditing(project.slug)} />
            )}
          </li>
        ))}
      </ul>

      <div className="mt-4">
        {editing === 'new' ? (
          <ProjectForm onDone={() => setEditing(null)} />
        ) : (
          <button type="button" className={PLAIN_BUTTON} onClick={() => setEditing('new')}>
            Add a project
          </button>
        )}
      </div>
    </Section>
  )
}

function ProjectRow({ project, onEdit }: { project: MyProject; onEdit: () => void }) {
  const remove = useSaveAndRefresh(() => deleteMyProject(project.slug))

  function handleDelete() {
    const question = `Delete the project "${project.name}"? Its videos are kept, without a project.`
    if (window.confirm(question)) remove.run(undefined)
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <p className="font-medium">{project.name}</p>
        <p className="font-mono text-xs text-gray-500">{project.slug}</p>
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

/** Adds a project when `project` is missing, edits it otherwise. */
function ProjectForm({ project, onDone }: { project?: MyProject; onDone: () => void }) {
  const [name, setName] = useState(project?.name ?? '')
  const [slug, setSlug] = useState(project?.slug ?? '')
  const [description, setDescription] = useState(project?.description ?? '')
  const [url, setUrl] = useState(project?.url ?? '')
  const [repoUrl, setRepoUrl] = useState(project?.repo_url ?? '')

  const save = useSaveAndRefresh(() => {
    const details = {
      name,
      description: textOrNull(description),
      url: textOrNull(url),
      repo_url: textOrNull(repoUrl),
    }
    return project ? updateMyProject(project.slug, details) : createMyProject({ slug, ...details })
  }, onDone)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    save.run(undefined)
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="max-w-xl space-y-3"
      aria-label={project ? `Edit ${project.name}` : 'New project'}
    >
      <Field label="Project name" name="name" errors={save.errors}>
        <input
          className={INPUT}
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
          maxLength={80}
        />
      </Field>
      {!project && (
        <Field
          label="Address"
          name="slug"
          errors={save.errors}
          hint="Lowercase letters, digits and hyphens, for example my-app. It cannot be changed later."
        >
          <input
            className={`${INPUT} font-mono`}
            value={slug}
            onChange={(event) => setSlug(event.target.value)}
            required
          />
        </Field>
      )}
      <Field label="Description (optional)" name="description" errors={save.errors}>
        <textarea
          className={INPUT}
          rows={2}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          maxLength={2000}
        />
      </Field>
      <Field label="Website (optional)" name="url" errors={save.errors}>
        <input className={INPUT} value={url} onChange={(event) => setUrl(event.target.value)} />
      </Field>
      <Field label="Source code link (optional)" name="repo_url" errors={save.errors}>
        <input
          className={INPUT}
          value={repoUrl}
          onChange={(event) => setRepoUrl(event.target.value)}
        />
      </Field>
      <FormMessage errors={save.errors} />
      <div className="flex gap-2">
        <button type="submit" className={PRIMARY_BUTTON} disabled={save.isSaving}>
          {save.isSaving ? 'Saving…' : project ? 'Save project' : 'Add project'}
        </button>
        <button type="button" className={PLAIN_BUTTON} onClick={onDone}>
          Cancel
        </button>
      </div>
    </form>
  )
}
