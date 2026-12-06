import { Link, Outlet } from 'react-router'

/** The frame around every page: header on top, the page below. */
export default function Layout() {
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-3">
          <Link to="/" className="text-xl font-bold tracking-tight">
            iReally.dev
          </Link>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
