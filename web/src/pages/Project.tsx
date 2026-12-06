import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'
import { getProject } from '../api/channels'
import { ErrorState, Loading } from '../components/States'
import VideoGrid from '../components/VideoGrid'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

export default function Project() {
  const { slug = '', project: projectSlug = '' } = useParams()
  const query = useQuery({
    queryKey: ['channel', slug, 'project', projectSlug],
    queryFn: () => getProject(slug, projectSlug),
  })
  useDocumentTitle(query.data?.project.name)

  if (query.isPending) return <Loading />
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />

  // The API already returns the videos in episode order.
  const { project, videos } = query.data
  return (
    <>
      <header className="mb-8">
        <p className="text-sm text-gray-600">
          A project by{' '}
          <Link to={`/c/${project.channel.slug}`} className="hover:underline">
            {project.channel.name}
          </Link>
        </p>
        <h1 className="mt-1 text-2xl font-bold">{project.name}</h1>
        {project.description && (
          <p className="mt-2 max-w-2xl whitespace-pre-line text-gray-700">{project.description}</p>
        )}
        <p className="mt-3 flex flex-wrap gap-4 text-sm">
          {isWebLink(project.url) && (
            <a href={project.url} target="_blank" rel="noreferrer" className="text-blue-700 hover:underline">
              Website
            </a>
          )}
          {isWebLink(project.repo_url) && (
            <a href={project.repo_url} target="_blank" rel="noreferrer" className="text-blue-700 hover:underline">
              Source code
            </a>
          )}
        </p>
      </header>
      <VideoGrid videos={videos} emptyMessage="No videos in this project yet." />
    </>
  )
}

/** Only link to http(s) addresses. These URLs are typed in by creators, and
 *  an href like "javascript:..." would run code when clicked. */
function isWebLink(url: string | null): url is string {
  return url !== null && /^https?:\/\//i.test(url)
}
