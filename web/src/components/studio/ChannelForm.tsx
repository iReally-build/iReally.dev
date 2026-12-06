import { useState, type FormEvent } from 'react'
import { createMyChannel, updateMyChannel } from '../../api/studio'
import type { MyChannel } from '../../api/types'
import { textOrNull } from '../../formErrors'
import { useStudioMutation } from '../../hooks/useStudioMutation'
import { Field, FormMessage, INPUT, PRIMARY_BUTTON } from './FormParts'

/** "My Channel!" -> "my-channel": a starting point for the address. */
function suggestSlug(name: string): string {
  return name
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 40)
}

/** Creates the channel when `channel` is missing, edits it otherwise. */
export default function ChannelForm({ channel }: { channel?: MyChannel }) {
  const [name, setName] = useState(channel?.name ?? '')
  const [slug, setSlug] = useState(channel?.slug ?? '')
  // Follow the name until the creator types their own slug.
  const [slugEdited, setSlugEdited] = useState(false)
  const [bio, setBio] = useState(channel?.bio ?? '')
  const [avatarUrl, setAvatarUrl] = useState(channel?.avatar_url ?? '')
  const [saved, setSaved] = useState(false)

  const save = useStudioMutation(
    () => {
      const details = { name, bio: textOrNull(bio), avatar_url: textOrNull(avatarUrl) }
      return channel ? updateMyChannel(details) : createMyChannel({ slug, ...details })
    },
    () => setSaved(true),
  )

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setSaved(false)
    save.run(undefined)
  }

  function handleNameChange(value: string) {
    setName(value)
    if (!channel && !slugEdited) setSlug(suggestSlug(value))
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-xl space-y-4" aria-label="Channel details">
      <Field label="Channel name" name="name" errors={save.errors}>
        <input
          className={INPUT}
          value={name}
          onChange={(event) => handleNameChange(event.target.value)}
          required
          maxLength={80}
        />
      </Field>

      {channel ? (
        <p className="text-sm text-gray-600">
          Address: <span className="font-mono">/c/{channel.slug}</span> (cannot be changed, so
          links keep working)
        </p>
      ) : (
        <Field
          label="Address"
          name="slug"
          errors={save.errors}
          hint={`Your channel will live at /c/${slug || '…'}. Lowercase letters, digits and hyphens; it cannot be changed later.`}
        >
          <input
            className={`${INPUT} font-mono`}
            value={slug}
            onChange={(event) => {
              setSlug(event.target.value)
              setSlugEdited(true)
            }}
            required
          />
        </Field>
      )}

      <Field label="About (optional)" name="bio" errors={save.errors}>
        <textarea
          className={INPUT}
          rows={3}
          value={bio}
          onChange={(event) => setBio(event.target.value)}
          maxLength={2000}
        />
      </Field>

      <Field
        label="Avatar image link (optional)"
        name="avatar_url"
        errors={save.errors}
        hint="A link to a square image, starting with https://"
      >
        <input
          className={INPUT}
          value={avatarUrl}
          onChange={(event) => setAvatarUrl(event.target.value)}
        />
      </Field>

      <FormMessage errors={save.errors} />
      <div className="flex items-center gap-3">
        <button type="submit" className={PRIMARY_BUTTON} disabled={save.isSaving}>
          {save.isSaving ? 'Saving…' : channel ? 'Save changes' : 'Create channel'}
        </button>
        {saved && <span className="text-sm text-green-700">Saved.</span>}
      </div>
    </form>
  )
}
