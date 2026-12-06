import { useMutation, useQueryClient } from '@tanstack/react-query'
import { NO_ERRORS, toFormErrors } from '../formErrors'

/** A save or delete made in the Studio or the admin pages. On success it
 *  refetches everything, because such a change can show up on any page
 *  (feed, channel, project, watch). `errors` is ready to hand to a form. */
export function useSaveAndRefresh<Input, Output>(
  mutationFn: (input: Input) => Promise<Output>,
  onSuccess?: (output: Output) => void,
) {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn,
    onSuccess: (output) => {
      void queryClient.invalidateQueries()
      onSuccess?.(output)
    },
  })
  return {
    run: mutation.mutate,
    isSaving: mutation.isPending,
    errors: mutation.isError ? toFormErrors(mutation.error) : NO_ERRORS,
    reset: mutation.reset,
  }
}
