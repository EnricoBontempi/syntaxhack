import { createContext, useContext, useEffect, useState } from 'react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router'

import { api, SERVE_ACCESSO } from '../api'
import { SceltaTema } from './Tema'

const Finto = createContext<(avviso: string) => void>(() => {})

/** Le pagine dicono alla cornice se i dati sono finti: l'avviso resta in cima. */
export function useFinto(finto: boolean | undefined, avviso = 'Demo data: invented people, no real sources'): void {
  const segna = useContext(Finto)
  useEffect(() => { if (finto !== undefined) segna(finto ? avviso : '') }, [finto, avviso, segna])
}

export function Cornice() {
  const [avviso, setAvviso] = useState('')
  const dove = useLocation()
  const vai = useNavigate()
  const qui = dove.pathname + dove.search

  useEffect(() => {
    const entra = () => {
      if (!qui.startsWith('/accesso')) vai(`/accesso?da=${encodeURIComponent(qui)}`, { replace: true })
    }
    window.addEventListener(SERVE_ACCESSO, entra)
    return () => window.removeEventListener(SERVE_ACCESSO, entra)
  }, [qui, vai])

  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }) }, [dove.pathname])

  return (
    <Finto value={setAvviso}>
      <div className="flex min-h-dvh flex-col">
        <a href="#contenuto" className="sr-only bg-accento px-4 py-3 font-semibold text-su-accento focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50">
          Skip to content
        </a>
        {avviso && (
          <p className="piccolo border-b border-filo bg-foglio py-1.5 text-center text-tenue" role="note">
            {avviso}
          </p>
        )}
        <header className="non-stampare border-b border-filo">
          <div className="colonna flex min-h-15 items-center justify-between gap-4">
            <Link to="/" className="inline-flex min-h-11 items-center gap-2.5 text-[1.0625rem] font-semibold">
              <Marchio /> Talent Dossier
            </Link>
            {dove.pathname !== '/accesso' && <nav aria-label="Main" className="piccolo">
              <Link to="/#new-search" className="inline-flex min-h-11 items-center underline-offset-4 hover:underline">
                New search
              </Link>
            </nav>}
          </div>
        </header>
        <main id="contenuto" className="flex-1" tabIndex={-1} style={{ outline: 'none' }}><Outlet /></main>
        <PiePagina entrata={dove.pathname !== '/accesso' && dove.pathname !== '/rimozione'} />
      </div>
    </Finto>
  )
}

function Marchio() {
  return (
    <svg viewBox="0 0 24 24" className="size-5 text-accento" fill="none" aria-hidden="true">
      <path d="M8 3H4v18h4M16 3h4v18h-4" stroke="currentColor" strokeWidth="2.2" />
      <circle cx="12" cy="12" r="2.4" fill="currentColor" />
    </svg>
  )
}

function PiePagina({ entrata }: { entrata: boolean }) {
  const vai = useNavigate()
  const esci = async () => {
    await api.esci().catch(() => {})
    vai('/accesso')
  }
  return (
    <footer className="non-stampare mt-24 border-t border-filo">
      <div className="colonna piccolo flex flex-wrap items-center gap-x-8 gap-y-3 py-7 text-tenue">
        <p className="mr-auto max-w-[34rem]">
          Only public professional data from papers and theses, deleted after 90 days.{' '}
          <Link to="/rimozione" className="collegamento">What we keep and how to be removed</Link>
        </p>
        <SceltaTema />
        {entrata && (
          <button type="button" onClick={() => void esci()} className="min-h-8 underline underline-offset-4 hover:text-inchiostro">
            Sign out
          </button>
        )}
      </div>
    </footer>
  )
}
