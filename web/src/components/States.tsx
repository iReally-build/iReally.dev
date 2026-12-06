import { Link } from 'react-router'
import { isNotFound } from '../api/client'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

export function Loading() {
  return <p className="py-12 text-center text-gray-500">Loading…</p>
}

export function NotFound() {
  useDocumentTitle('Not found')
  return (
    <div className="py-12 text-center">
      <h1 className="text-2xl font-bold">Not found</h1>
      <p className="mt-2 text-gray-600">There is nothing at this address.</p>
      <Link to="/" className="mt-4 inline-block text-blue-700 hover:underline">
        Back to the home page
      </Link>
    </div>
  )
}

type ErrorStateProps = {
  error: unknown
  onRetry: () => void
}

/** What to show when a query failed: "Not found" for a missing thing,
 *  otherwise a message with a retry button. */
export function ErrorState({ error, onRetry }: ErrorStateProps) {
  if (isNotFound(error)) return <NotFound />
  return (
    <div className="py-12 text-center" role="alert">
      <h1 className="text-2xl font-bold">Something went wrong</h1>
      <p className="mt-2 text-gray-600">We could not reach iReally.dev. Please try again.</p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-4 rounded bg-gray-900 px-4 py-2 text-white hover:bg-gray-700"
      >
        Try again
      </button>
    </div>
  )
}
