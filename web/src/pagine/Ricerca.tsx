import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, NavLink, Outlet, useNavigate, useOutletContext, useParams } from 'react-router'

import { api } from '../api'
import { EtichettaDemo, StatoDellaRicerca } from '../componenti/Esiti'
import { Icona } from '../componenti/Segni'
import { Attesa, ErroreCampo, MessaggioErrore } from '../componenti/Stati'
import { testoErrore, useTitolo } from '../ganci'
import { useRicerca, type Seguito } from '../seguito'
import { ESITI_RICERCA, STATI_APERTI } from '../testi'
import type { Ricerca } from '../tipi'
import { Arresto } from './Arresto'
import { NonTrovata } from './NonTrovata'

export type Contesto = Omit<Seguito, 'ricerca'> & { r: Ricerca }
export const useContesto = () => useOutletContext<Contesto>()

type Passo = 'brief' | 'requirements' | 'run' | 'results'
const PASSI: [Passo, string][] = [
  ['brief', 'Brief'], ['requirements', 'Requirements'], ['run', 'Run'], ['results', 'Results'],
]

const raggiunti = (r: Ricerca): Passo[] => [
  'brief',
  ...(r.requisiti.length && r.stato !== 'requisiti' ? ['requirements' as const] : []),
  ...(r.confermata ? ['run' as const] : []),
  ...(r.stato === 'finita' ? ['results' as const] : []),
]
const giusto = (r: Ricerca) => raggiunti(r).at(-1)!

/** Un indirizzo per ricerca, quattro passi. Quelli già fatti restano apribili. */
export function PaginaRicerca() {
  const { id = '' } = useParams()
  return <Una key={id} id={id} />
}

export function PassoGiusto() {
  const { r } = useContesto()
  return <Navigate to={`/r/${r.id}/${giusto(r)}`} replace />
}

function Una({ id }: { id: string }) {
  const { ricerca: r, ...seguito } = useRicerca(id)
  useTitolo(r ? `${r.esito ? ESITI_RICERCA[r.esito] : STATI_APERTI[r.stato]}: ${r.titolo}` : 'Search')
  const annuncio = useAnnuncio(r)
  useAvanti(r)
  const { errore, ricarica } = seguito
  if (!r) {
    if (errore?.stato === 404) {
      return <NonTrovata titolo="This search does not exist" testo="It may have been deleted: searches and dossiers are kept for 90 days." />
    }
    if (errore && errore.stato !== 401) return <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} />
    return <Attesa />
  }
  return (
    <>
      <p className="sr-only" role="status">{annuncio}</p>
      <Testata r={r} />
      <div className="colonna pt-6 md:pt-8">
        {r.esito && r.stato !== 'finita' && <Arresto ricerca={r} ricarica={ricarica} />}
        {r.stato === 'guasta' || r.esito !== null || (!errore && seguito.collegato) ? null : <Scollegata />}
        <Outlet context={{ r, ...seguito } satisfies Contesto} />
      </div>
    </>
  )
}

function Testata({ r }: { r: Ricerca }) {
  const fatti = raggiunti(r)
  return (
    <div className="non-stampare border-b border-filo bg-piano">
      <div className="colonna pt-5">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <p className="min-w-0 flex-1 basis-72 text-[1.05rem] font-semibold [overflow-wrap:anywhere]">{r.titolo}</p>
          <div className="flex items-center gap-2">
            {r.finto && <EtichettaDemo />}
            <StatoDellaRicerca stato={r.stato} esito={r.esito} />
          </div>
        </div>
        {r.finto && (
          <p className="piccolo mt-1 text-tenue" role="note">
            Demo: scripted answers, invented people. Nothing here describes a real person.
          </p>
        )}
        <nav aria-label="Steps" className="mt-3">
          <ol className="flex gap-1 sm:gap-2">
            {PASSI.map(([passo, nome], n) => (
              <li key={passo} className="min-w-0 flex-1 sm:flex-none">
                <Tappa r={r} passo={passo} nome={nome} numero={n + 1} fatto={fatti.includes(passo)} />
              </li>
            ))}
          </ol>
        </nav>
      </div>
    </div>
  )
}

function Tappa({ r, passo, nome, numero, fatto }: { r: Ricerca; passo: Passo; nome: string; numero: number; fatto: boolean }) {
  const dentro = (
    <>
      <span className="dato hidden sm:inline" aria-hidden="true">{numero}</span> {nome}
    </>
  )
  const base = 'flex min-h-11 items-center justify-center gap-2 border-b-2 px-1 text-[0.9rem] sm:justify-start sm:px-3 sm:text-[0.95rem]'
  if (!fatto) return <span className={`${base} border-transparent text-tenue opacity-60`} aria-disabled="true">{dentro}</span>
  return (
    <NavLink
      to={`/r/${r.id}/${passo}`}
      className={({ isActive }) => `${base} ${isActive ? 'border-fonte font-semibold' : 'border-transparent text-tenue hover:text-testo'}`}
    >
      {dentro}
    </NavLink>
  )
}

/** Solo il passo che chiede qualcosa a chi guarda porta avanti da sé, e una volta sola. */
function useAvanti(r: Ricerca | null) {
  const prima = useRef(r?.stato)
  const vai = useNavigate()
  const [id, stato] = [r?.id, r?.stato]
  useEffect(() => {
    const era = prima.current
    prima.current = stato
    const verso = era === 'requisiti' && stato === 'da_confermare' ? 'requirements'
      : era === 'da_confermare' && stato === 'in_corso' ? 'run' : ''
    if (!verso) return
    void vai(`/r/${id}/${verso}`, { replace: true })
    document.getElementById('contenuto')?.focus({ preventScroll: true })
    window.scrollTo(0, 0)
  }, [id, stato, vai])
}

function useAnnuncio(r: Ricerca | null): string {
  const prima = useRef(r?.stato)
  const testo = useRef('')
  if (r && prima.current && prima.current !== r.stato) {
    testo.current = r.esito ? `${ESITI_RICERCA[r.esito]}.` : `${STATI_APERTI[r.stato]}.`
  }
  useEffect(() => { prima.current = r?.stato }, [r?.stato])
  return testo.current
}

function Scollegata() {
  return (
    <p className="mb-5 flex items-baseline gap-2.5 rounded-lg border border-avviso/50 px-4 py-3" role="status">
      <Icona forma="errore" className="translate-y-0.5 text-avviso" />
      <span>Live updates paused, reconnecting. The search keeps running on the server.</span>
    </p>
  )
}

/** Fermare con una conferma: ciò che è già scritto resta. */
export function Ferma({ r, ricarica, testo, etichetta }: {
  r: Ricerca; ricarica: () => Promise<void>; testo: string; etichetta: string
}) {
  const [chiede, setChiede] = useState(false)
  const [errore, setErrore] = useState('')
  if (r.fermata) return <p className="piccolo text-avviso" role="status">Stopping. Work already started is being closed.</p>
  const ferma = async () => {
    try {
      await api.ferma(r.id)
      await ricarica()
    } catch (e) { setErrore(testoErrore(e)) }
    setChiede(false)
  }
  if (!chiede) {
    return (
      <div>
        <button type="button" className="bottone bottone-basso bottone-fermo" onClick={() => setChiede(true)}>{etichetta}</button>
        {errore && <div role="alert"><ErroreCampo id="errore-ferma">{errore}</ErroreCampo></div>}
      </div>
    )
  }
  return (
    <div className="flex flex-wrap items-center gap-2.5" role="group" aria-label="Confirm stop">
      <p className="piccolo basis-full sm:basis-auto">{testo}</p>
      <button type="button" autoFocus className="bottone bottone-basso bottone-fermo" onClick={() => void ferma()}>Stop now</button>
      <button type="button" className="bottone bottone-basso" onClick={() => setChiede(false)}>Keep going</button>
    </div>
  )
}

export const TornaAlleRicerche = () => <Link to="/" className="bottone">All searches</Link>
