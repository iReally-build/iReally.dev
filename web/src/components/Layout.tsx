import { Link, Outlet } from 'react-router'
import { useCurrentUser } from '../hooks/useCurrentUser'
import AccountMenu from './AccountMenu'

/** The frame around every page: header on top, the page below. */
export default function Layout() {
  const { user } = useCurrentUser()
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-6">
            <Link to="/" className="text-xl font-bold tracking-tight">
              iReally.dev
            </Link>
            {user && (
              <>
                <Link to="/subscriptions" className="text-sm text-gray-700 hover:underline">
                  Subscriptions
                </Link>
                <Link to="/studio" className="text-sm text-gray-700 hover:underline">
                  Studio
                </Link>
                {user.is_admin && (
                  <Link to="/admin" className="text-sm text-gray-700 hover:underline">
                    Admin
                  </Link>
                )}
              </>
            )}
          </div>
          <AccountMenu />
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
