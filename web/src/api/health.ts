import { get } from './client'

export type Health = {
  status: string
  db: boolean
}

export function getHealth(): Promise<Health> {
  return get<Health>('/health')
}
