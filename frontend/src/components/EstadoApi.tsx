import { useEffect, useState } from 'react'
import { consultarHealth, TIMEOUT_HEALTH_MS, type EstadoConexion } from '../api/health'

const TEXTO: Record<EstadoConexion, string> = {
  verificando: 'Verificando…',
  ok: 'Conectado',
  error: 'Sin conexión',
}

export function EstadoApi({ timeoutMs = TIMEOUT_HEALTH_MS }: { timeoutMs?: number }) {
  const [estado, setEstado] = useState<EstadoConexion>('verificando')

  useEffect(() => {
    const ctrl = new AbortController()
    consultarHealth(ctrl.signal, timeoutMs).then((e) => {
      if (!ctrl.signal.aborted) setEstado(e)
    })
    return () => ctrl.abort()
  }, [timeoutMs])

  return (
    <div className="estado" data-estado={estado} role="status" aria-live="polite">
      <span className="estado__punto" aria-hidden="true" />
      <span>{TEXTO[estado]}</span>
    </div>
  )
}
