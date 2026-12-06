import { useQuery } from '@tanstack/react-query'
import { getCurrentUser } from '../api/auth'
import { ApiError } from '../api/client'
import { CURRENT_USER_KEY } from '../queryClient'

/** Who is signed in. `user` is null for a visitor and undefined while we
 *  are still finding out. Every component using this shares one request. */
export function useCurrentUser() {
  const query = useQuery({
    queryKey: CURRENT_USER_KEY,
    queryFn: async () => {
      try {
        return await getCurrentUser()
      } catch (error) {
        // A 401 here means the session ended; that is "signed out", not an error.
        if (error instanceof ApiError && error.status === 401) return null
        throw error
      }
    },
    // The answer only changes when someone signs in or out, and both of
    // those update this query themselves.
    staleTime: Infinity,
    retry: false,
  })
  return { user: query.data, isLoading: query.isPending }
}
