import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { EstadoApi } from './EstadoApi'

function mockFetch(respuesta: Response | Error) {
  return vi
    .spyOn(globalThis, 'fetch')
    .mockImplementation(() =>
      respuesta instanceof Error ? Promise.reject(respuesta) : Promise.resolve(respuesta),
    )
}

const json = (body: unknown, status: number) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

describe('EstadoApi (CA-12)', () => {
  it('muestra "Verificando…" mientras consulta', () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise(() => {}))
    render(<EstadoApi />)
    expect(screen.getByText('Verificando…')).toBeInTheDocument()
  })

  it('consulta /api/v1/health', async () => {
    const spy = mockFetch(json({ status: 'ok', db: 'ok' }, 200))
    render(<EstadoApi />)
    await screen.findByText('Conectado')
    expect(spy).toHaveBeenCalledWith('/api/v1/health', expect.anything())
  })

  it('muestra "Conectado" cuando la API y la base están ok', async () => {
    mockFetch(json({ status: 'ok', db: 'ok' }, 200))
    render(<EstadoApi />)
    const estado = await screen.findByText('Conectado')
    expect(estado.closest('[data-estado]')).toHaveAttribute('data-estado', 'ok')
  })

  it('muestra "Sin conexión" cuando la base está caída (503)', async () => {
    mockFetch(json({ status: 'degraded', db: 'error' }, 503))
    render(<EstadoApi />)
    const estado = await screen.findByText('Sin conexión')
    expect(estado.closest('[data-estado]')).toHaveAttribute('data-estado', 'error')
  })

  it('muestra "Sin conexión" cuando la API no responde', async () => {
    mockFetch(new TypeError('Failed to fetch'))
    render(<EstadoApi />)
    expect(await screen.findByText('Sin conexión')).toBeInTheDocument()
  })

  it('muestra "Sin conexión" si la API no responde dentro del tiempo límite', async () => {
    // fetch que nunca resuelve, salvo que lo aborten (API colgada)
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      (_url, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () =>
            reject(new DOMException('Timeout', 'TimeoutError')),
          )
        }),
    )
    render(<EstadoApi timeoutMs={50} />)
    expect(await screen.findByText('Sin conexión')).toBeInTheDocument()
  })
})
