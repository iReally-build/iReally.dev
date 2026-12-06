import { useLocalSearchParams, useRouter } from 'expo-router'
import { useEffect } from 'react'
import { Loading } from '../components/ScreenState'
import { finishSignIn } from '../signIn'

/** Where the browser sends the app after GitHub sign-in: /auth?code=...
 *
 *  On iPhone the sign-in sheet hands the address straight back to
 *  startSignIn() and this screen never shows. On Android the address can
 *  arrive as an ordinary link instead, which opens this screen. Either
 *  way the code is used once (finishSignIn shares the attempt), and the
 *  user ends up back where they were.
 */
export default function AuthReturn() {
  const { code } = useLocalSearchParams<{ code?: string }>()
  const router = useRouter()

  useEffect(() => {
    const done = typeof code === 'string' ? finishSignIn(code) : Promise.resolve()
    done
      // A code we did not ask for, or one already used: nothing to do.
      .catch(() => {})
      .finally(() => {
        if (router.canGoBack()) router.back()
        else router.replace('/')
      })
    // The empty list means: run once, when the screen opens.
  }, [])

  return <Loading />
}
