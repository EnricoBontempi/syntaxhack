import { useEffect } from 'react'
import { Link, useLocation } from 'react-router'

import { api } from '../api'
import { useFinto } from '../componenti/Cornice'
import { NuovaRicerca } from '../componenti/NuovaRicerca'
import { Icona } from '../componenti/Segni'
import { Attesa, MessaggioErrore } from '../componenti/Stati'
import { data, plurale } from '../formato'
import { useDati, useTitolo } from '../ganci'
import type { StatoRicerca, VoceElenco } from '../tipi'

const AGGIORNA = 8000

export function Casa() {
  const { dati, errore, ricarica } = useDati(api.elenco, 'elenco')
  const { hash, state } = useLocation()
  useTitolo('')
  useFinto(dati?.finto, 'Demo mode: new searches use invented people, no real sources')

  const inCorso = dati?.ricerche.some((r) => r.stato === 'in_corso' || r.stato === 'requisiti')
  useEffect(() => {
    if (!inCorso) return
    const t = setInterval(() => void ricarica(), AGGIORNA)
    return () => clearInterval(t)
  }, [inCorso, ricarica])

  const pronto = dati !== null
  useEffect(() => {
    if (pronto && hash === '#new-search') document.getElementById('new-search')?.scrollIntoView()
  }, [pronto, hash, state])

  if (!dati) {
    if (errore?.stato === 401) return <Attesa />
    return errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa />
  }
  const pronte = dati.ricerche.filter((r) => r.pronta && r.stato === 'finita')
  const altre = dati.ricerche.filter((r) => !(r.pronta && r.stato === 'finita'))
  return (
    <div className="colonna">
      <section className="grid items-end gap-x-16 gap-y-10 pt-12 pb-14 md:pt-16 lg:grid-cols-[minmax(0,1fr)_25rem]">
        <div>
          <h1 className="titolo-1 max-w-[21ch]">
            From a job description to ten people at most, with evidence you can reopen
          </h1>
          <p className="mt-5 max-w-[38rem] text-tenue">
            Some skills leave their trace in papers and theses, not in online profiles. Talent
            Dossier reads those sources and shows the sentence, the link and the date behind every
            claim. When the sources are not enough, it says so.
          </p>
        </div>
        <Campione />
      </section>
      {pronte.length > 0 && <Pronte voci={pronte} />}
      <NuovaRicerca ruolo={dati.ruolo} />
      <Altre voci={altre} />
    </div>
  )
}

/** Com'è fatta un'affermazione: persona inventata, dal contratto. */
function Campione() {
  return (
    <figure className="hidden lg:block">
      <div className="border-t-2 border-inchiostro pt-4">
        <p className="titolo-2">Ada Inventati</p>
        <p className="mt-2">
          Proposed a near-wall turbulence model <strong className="text-accento">[T1]</strong> and
          compared computed results with an experiment <strong className="text-accento">[P1]</strong>.
        </p>
        <div className="mt-4 border-l-2 border-accento pl-4">
          <p className="italic">“The computed results are compared with a single experimental case.”</p>
          <p className="piccolo mt-1.5 text-tenue">
            <strong className="text-accento">[P1]</strong> Paper, 3 September 2025. Read on 20 December 2026.
          </p>
        </div>
      </div>
      <figcaption className="piccolo mt-3 text-tenue">How a claim looks. This person is invented.</figcaption>
    </figure>
  )
}

function Pronte({ voci }: { voci: VoceElenco[] }) {
  return (
    <section aria-labelledby="pronte" className="pb-20">
      <h2 id="pronte" className="titolo-3 pb-3">Ready-made dossiers</h2>
      <ul className="border-t border-inchiostro">
        {voci.map((r) => (
          <li key={r.id} className="border-b border-filo">
            <Link to={`/r/${r.id}`} className="group grid gap-x-10 gap-y-2 py-6 md:grid-cols-[minmax(0,1fr)_13rem]">
              <span>
                <span className="titolo-2 block decoration-accento decoration-1 underline-offset-[0.18em] group-hover:underline">
                  {r.titolo}
                </span>
                {r.nota && <span className="mt-1.5 block max-w-[40rem] text-tenue">{r.nota}</span>}
              </span>
              <span className="piccolo md:pt-1.5 md:text-right">
                <strong className="block text-base font-semibold text-accento">
                  {plurale(r.persone ?? 0, 'person', 'people')}
                </strong>
                <span className="text-tenue">
                  from {r.trovate ?? 0} found, {r.esaminate ?? 0} examined
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}

const STATI: Record<StatoRicerca, string> = {
  requisiti: 'Reading the job description',
  da_confermare: 'Requirements to confirm',
  in_corso: 'Searching now',
  finita: 'Dossier ready',
  non_partita: 'Did not start',
  senza_fonti: 'Stopped without results',
  annullata: 'Cancelled',
  guasta: 'Interrupted by a fault',
}
const VIVE: StatoRicerca[] = ['requisiti', 'in_corso']

function Altre({ voci }: { voci: VoceElenco[] }) {
  if (!voci.length) return null
  return (
    <section aria-labelledby="altre" className="pt-20">
      <h2 id="altre" className="titolo-3 pb-3">Other searches</h2>
      <ul className="border-t border-bordo">
        {voci.map((r) => (
          <li key={r.id} className="border-b border-filo">
            <Link to={`/r/${r.id}`} className="group grid gap-x-8 gap-y-0.5 py-3.5 md:grid-cols-[minmax(0,1fr)_15rem_10rem] md:items-baseline">
              <span className="underline-offset-4 group-hover:underline">{r.titolo}</span>
              <span className={`piccolo inline-flex items-baseline gap-1.5 ${r.stato === 'da_confermare' ? 'font-semibold' : ''}`}>
                {VIVE.includes(r.stato) && <Icona forma="attesa" className="translate-y-0.5 text-accento" />}
                {STATI[r.stato]}
                {r.stato === 'finita' && r.persone !== null && `, ${plurale(r.persone, 'person', 'people')}`}
              </span>
              <span className="piccolo text-tenue md:text-right">{data(r.creata)}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}
