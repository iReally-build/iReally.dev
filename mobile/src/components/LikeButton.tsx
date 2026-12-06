import { useMutation, useQueryClient, type QueryKey } from '@tanstack/react-query'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import type { Video } from '../api/types'
import { likeVideo, unlikeVideo } from '../api/videos'
import { formatCount } from '../format'
import { useCurrentUser } from '../hooks/useCurrentUser'
import { offerSignIn } from '../signIn'
import { colors } from '../theme'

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

    // Optimistic update: change the screen before the API answers, so the
    // tap feels instant. Remember the old video in case we must undo.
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

  function handlePress() {
    if (!user) {
      // Visitors can see the count; liking needs an account. Nothing is
      // sent to the API here.
      offerSignIn('Sign in to like videos.')
      return
    }
    mutation.mutate(!video.liked_by_me)
  }

  const liked = video.liked_by_me
  return (
    <View style={styles.box}>
      <Pressable
        onPress={handlePress}
        // One request at a time, so fast double taps cannot cross each other.
        // Also off until we know whether someone is signed in.
        disabled={mutation.isPending || user === undefined}
        style={[styles.button, liked && styles.buttonOn]}
        accessibilityRole="button"
        accessibilityState={{ selected: liked }}
        accessibilityLabel={liked ? 'Unlike this video' : 'Like this video'}
      >
        <Text style={[styles.text, liked && styles.textOn]}>
          {liked ? '♥' : '♡'} {formatCount(video.like_count)}
        </Text>
      </Pressable>
      {mutation.isError && (
        <Text style={styles.error} accessibilityRole="alert">
          Could not save. Please try again.
        </Text>
      )}
    </View>
  )
}

const styles = StyleSheet.create({
  box: { alignItems: 'flex-end' },
  button: {
    borderRadius: 999,
    borderWidth: 1,
    borderColor: colors.faint,
    backgroundColor: colors.card,
    paddingHorizontal: 16,
    paddingVertical: 7,
  },
  buttonOn: { borderColor: colors.text, backgroundColor: colors.text },
  text: { fontSize: 14, color: colors.text },
  textOn: { color: '#ffffff' },
  error: { marginTop: 4, fontSize: 12, color: colors.danger },
})
