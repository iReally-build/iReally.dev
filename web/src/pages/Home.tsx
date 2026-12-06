import { useQuery } from '@tanstack/react-query'
import { getHealth } from '../api/health'

export default function Home() {
  const health = useQuery({ queryKey: ['health'], queryFn: getHealth })

  return (
    <main className="mx-auto max-w-xl p-8">
      <h1 className="text-3xl font-bold">iReally.dev</h1>
      <p className="mt-4 text-gray-700">
        API status:{' '}
        {health.isPending && 'checking…'}
        {health.isError && <span className="text-red-600">unreachable</span>}
        {health.data && (
          <span className="text-green-700">
            {health.data.status} (database {health.data.db ? 'connected' : 'down'})
          </span>
        )}
      </p>
    </main>
  )
}
