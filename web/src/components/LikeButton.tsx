import { useMutation, useQueryClient, type QueryKey } from '@tanstack/react-query'
import { loginUrl } from '../api/auth'
import type { Video } from '../api/types'
import { likeVideo, unlikeVideo } from '../api/videos'
import { useCurrentUser } from '../hooks/useCurrentUser'

type LikeButtonProps = {
  video: Video
  /** The query that holds this video, so the button can update it. */
  queryKey: QueryKey
}

export default function LikeButton({ video, queryKey }: LikeButtonProps) {
  const { user } = useCurrentUser()
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: (like: boolean) => (like ? likeVideo(video.id) : unlikeVideo(video.id)),

    // Optimistic update: change the page before the API answers, so the
    // click feels instant. Remember the old video in case we must undo.
    onMutate: async (like) => {
      // Stop a refetch that is in flight from overwriting our change.
      await queryClient.cancelQueries({ queryKey })
      const previous = queryClient.getQueryData<Video>(queryKey)
      queryClient.setQueryData<Video>(queryKey, (cached) =>
        cached && {
          ...cached,
          liked_by_me: like,
          like_count: Math.max(0, cached.like_count + (like ? 1 : -1)),
        },
      )
      return { previous }
    },
    // The request failed: put the old video back.
    onError: (_error, _like, context) => {
      queryClient.setQueryData(queryKey, context?.previous)
    },
    // The API's numbers are the truth (someone else may have liked it meanwhile).
    onSuccess: (result) => {
      queryClient.setQueryData<Video>(queryKey, (cached) =>
        cached && { ...cached, liked_by_me: result.liked, like_count: result.like_count },
      )
    },
  })

  function handleClick() {
    if (!user) {
      // Visitors can see the count; liking needs an account.
      window.location.assign(loginUrl)
      return
    }
    mutation.mutate(!video.liked_by_me)
  }

  const liked = video.liked_by_me
  return (
    <div>
      <button
        type="button"
        onClick={handleClick}
        // One request at a time, so fast double clicks cannot cross each other.
        disabled={mutation.isPending}
        aria-pressed={liked}
        aria-label={liked ? 'Unlike this video' : user ? 'Like this video' : 'Sign in to like this video'}
        className={
          liked
            ? 'flex items-center gap-2 rounded-full bg-gray-900 px-4 py-1.5 text-sm text-white'
            : 'flex items-center gap-2 rounded-full border border-gray-300 bg-white px-4 py-1.5 text-sm hover:bg-gray-100'
        }
      >
        <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true"
          fill={liked ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="2">
          <path
            strokeLinejoin="round"
            d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"
          />
        </svg>
        <span>{video.like_count}</span>
      </button>
      {mutation.isError && (
        <p className="mt-1 text-right text-xs text-red-700" role="alert">
          Could not save. Please try again.
        </p>
      )}
    </div>
  )
}
