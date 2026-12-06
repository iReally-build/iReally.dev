// The one place that knows how to reach the API. Pages call the typed
// functions in this folder instead of using fetch directly.
const API_URL = import.meta.env.VITE_API_URL

export async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`)
  if (!response.ok) {
    throw new Error(`GET ${path} failed with status ${response.status}`)
  }
  return response.json() as Promise<T>
}
