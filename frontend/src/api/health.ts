export type EstadoConexion = 'verificando' | 'ok' | 'error'

export interface HealthResponse {
  status: 'ok' | 'degraded'
  db: 'ok' | 'error'
}

export const TIMEOUT_HEALTH_MS = 5000

/** Consulta /api/v1/health. Nunca lanza: cualquier fallo o timeout es 'error'. */
export async function consultarHealth(
  signal?: AbortSignal,
  timeoutMs = TIMEOUT_HEALTH_MS,
): Promise<EstadoConexion> {
  const limite = AbortSignal.timeout(timeoutMs)
  try {
    const r = await fetch('/api/v1/health', {
      signal: signal ? AbortSignal.any([signal, limite]) : limite,
    })
    if (!r.ok) return 'error'
    const body = (await r.json()) as HealthResponse
    return body.status === 'ok' && body.db === 'ok' ? 'ok' : 'error'
  } catch {
    return 'error'
  }
}
