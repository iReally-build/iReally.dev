import { useEffect } from 'react'

const SITE = 'iReally.dev'

/** Set the browser tab title. Pass undefined while the data is loading. */
export function useDocumentTitle(title?: string) {
  useEffect(() => {
    document.title = title ? `${title} · ${SITE}` : SITE
  }, [title])
}
