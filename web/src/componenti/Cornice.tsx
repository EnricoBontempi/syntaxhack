import { useEffect } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router'

import { api, SERVE_ACCESSO } from '../api'
import { useDati } from '../ganci'
import { Icona } from './Segni'

export function Cornice() {
  const dove = useLocation()
  const vai = useNavigate()
  const qui = dove.pathname + dove.search
  const fuori = dove.pathname === '/accesso' || dove.pathname === '/rimozione'
  const { dati: s } = useDati(async () => (fuori ? null : api.sistema()), String(fuori))

  useEffect(() => {
    const entra = () => {
      if (!qui.startsWith('/accesso')) vai(`/accesso?da=${encodeURIComponent(qui)}`, { replace: true })
    }
    window.addEventListener(SERVE_ACCESSO, entra)
    return () => window.removeEventListener(SERVE_ACCESSO, entra)
  }, [qui, vai])

  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }) }, [dove.pathname])

  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#contenuto" className="sr-only bg-fonte px-4 py-3 font-semibold text-su-fonte focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50">
        Skip to content
      </a>
      <header className="non-stampare border-b border-filo bg-piano">
        <div className="colonna flex min-h-15 flex-wrap items-center gap-x-3 sm:gap-x-6">
          <Link to="/" className="inline-flex min-h-11 items-center gap-2 text-[1rem] font-bold sm:gap-2.5 sm:text-[1.05rem] tracking-tight [font-stretch:112%]">
            <Marchio /> Talent Dossier
          </Link>
          {!fuori && (
            <nav aria-label="Main" className="ml-auto flex items-center gap-1 sm:ml-0">
              <Voce a="/">Searches</Voce>
              <Voce a="/new">New search</Voce>
            </nav>
          )}
          {!fuori && s && <Servizio reale={s.reale} />}
        </div>
      </header>
      <main id="contenuto" className="flex-1" tabIndex={-1}><Outlet /></main>
      <PiePagina entrata={!fuori} conPassword={s?.senza_password === false} />
    </div>
  )
}

function Voce({ a, children }: { a: string; children: string }) {
  return (
    <NavLink
      to={a} end
      className={({ isActive }) => `inline-flex min-h-11 items-center rounded-md px-1.5 text-[0.9rem] sm:px-3 sm:text-[0.95rem] ${isActive ? 'font-semibold text-testo' : 'text-tenue hover:text-testo'}`}
    >
      {children}
    </NavLink>
  )
}

/** Cosa può fare questo server: si vede sempre, e porta alla spiegazione. */
function Servizio({ reale }: { reale: boolean }) {
  return (
    <Link to="/system" className="ml-auto hidden min-h-11 items-center sm:inline-flex">
      <span className="etichetta text-tenue hover:border-bordo hover:text-testo">
        <Icona forma={reale ? 'pieno' : 'punti'} className={reale ? 'text-fonte' : 'text-avviso'} />
        {reale ? 'Real sources connected' : 'Demo only: real services not connected'}
      </span>
    </Link>
  )
}

function Marchio() {
  return (
    <svg viewBox="0 0 24 24" className="size-5" fill="none" aria-hidden="true">
      <path d="M8 3H4v18h4M16 3h4v18h-4" stroke="currentColor" strokeWidth="2.2" />
      <circle cx="12" cy="12" r="2.6" fill="var(--fonte)" />
    </svg>
  )
}

function PiePagina({ entrata, conPassword }: { entrata: boolean; conPassword: boolean }) {
  const vai = useNavigate()
  const esci = async () => {
    await api.esci().catch(() => {})
    vai('/accesso')
  }
  return (
    <footer className="non-stampare mt-20 border-t border-filo">
      <div className="colonna piccolo flex flex-wrap items-center gap-x-8 gap-y-2 py-6 text-tenue">
        <p className="mr-auto max-w-[52rem]">
          Only public professional data from papers and theses, deleted after 90 days.{' '}
          <Link to="/rimozione" className="collegamento">What we keep and how to be removed</Link>
        </p>
        {entrata && <Link to="/system" className="bottone-testo inline-flex items-center">How it works</Link>}
        {entrata && conPassword && <button type="button" onClick={() => void esci()} className="bottone-testo">Sign out</button>}
      </div>
    </footer>
  )
}
