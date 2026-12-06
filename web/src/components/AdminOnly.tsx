import type { ReactNode } from 'react'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { Loading, NotFound } from './States'

/** Shows its children to admins. Everyone else gets the same "Not found"
 *  as for any unknown address, so the page does not advertise itself.
 *  This is only about what is shown: the API checks every admin request. */
export default function AdminOnly({ children }: { children: ReactNode }) {
  const { user, isLoading } = useCurrentUser()
  if (isLoading) return <Loading />
  if (!user?.is_admin) return <NotFound />
  return <>{children}</>
}
