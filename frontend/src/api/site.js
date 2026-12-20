export async function getSite() {
  const response = await fetch('/api/site', { signal: AbortSignal.timeout(5000) })
  if (!response.ok) throw new Error(`站点接口返回 ${response.status}`)
  return response.json()
}
