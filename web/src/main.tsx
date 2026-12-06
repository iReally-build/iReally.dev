import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router'
import { ApiError } from './api/client'
import Layout from './components/Layout'
import { NotFound } from './components/States'
import './index.css'
import Admin from './pages/Admin'
import AdminChannel from './pages/AdminChannel'
import Channel from './pages/Channel'
import Home from './pages/Home'
import Project from './pages/Project'
import Studio from './pages/Studio'
import Subscriptions from './pages/Subscriptions'
import Watch from './pages/Watch'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Retry once for network hiccups and server errors, but never for a
      // 4xx: asking again will not make a missing video appear.
      retry: (failureCount, error) =>
        failureCount < 1 && !(error instanceof ApiError && error.status < 500),
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Home />} />
            <Route path="/watch/:id" element={<Watch />} />
            <Route path="/subscriptions" element={<Subscriptions />} />
            <Route path="/studio" element={<Studio />} />
            <Route path="/admin" element={<Admin />} />
            <Route path="/admin/channels/:id" element={<AdminChannel />} />
            <Route path="/c/:slug" element={<Channel />} />
            <Route path="/c/:slug/:project" element={<Project />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
