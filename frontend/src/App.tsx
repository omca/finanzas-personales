import { EstadoApi } from './components/EstadoApi'

export default function App() {
  return (
    <main className="app">
      <header>
        <h1>Finanzas Personales</h1>
        <p className="subtitulo">¿En qué se va mi sueldo?</p>
      </header>
      <section className="tarjeta">
        <h2>Estado del sistema</h2>
        <EstadoApi />
      </section>
    </main>
  )
}
