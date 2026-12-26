import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'

import { api } from '../api'
import { PannelloProva } from '../componenti/PannelloProva'
import { ApriProva, type Citazione } from '../componenti/Richiami'
import { Scambi } from '../componenti/Scambi'
import { Scheda } from '../componenti/Scheda'
import { Icona } from '../componenti/Segni'
import { Attesa, MessaggioErrore } from '../componenti/Stati'
import { PannelloValutazione } from '../componenti/Valutazione'
import { useDati, useTitolo } from '../ganci'
import { T } from '../testi'
import type { Dossier, Scheda as Dati, Valutazione } from '../tipi'
import { leggiValutazioni, useValutazione, VUOTA } from '../valutazioni'
import { useContesto } from './Ricerca'

/** Una persona: dal dossier, oppure com'è adesso mentre la si esamina. */
export function Candidato({ provvisoria = false }: { provvisoria?: boolean }) {
  const { persona = '' } = useParams()
  return provvisoria ? <Provvisoria key={persona} persona={persona} /> : <Definitiva key={persona} persona={persona} />
}

function Definitiva({ persona }: { persona: string }) {
  const { r } = useContesto()
  const { dati, errore, ricarica } = useDati(async () => {
    const [d, v] = await Promise.all([api.dossier(r.id), leggiValutazioni(r.id)])
    return { d, v }
  }, `${r.id}/${persona}`)
  if (!dati) return errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa testo="Opening the evidence…" />
  const p = dati.d.persone.find((x) => x.id === persona)
  if (!p) return <Assente ricerca={r.id} />
  return <Aperta d={dati.d} p={p} finto={r.finto} iniziale={dati.v[persona] ?? VUOTA} />
}

function Aperta({ d, p, finto, iniziale }: { finto: boolean; d: Dossier; p: Dati; iniziale: Valutazione }) {
  const g = useValutazione(d.ricerca_id, p.id, iniziale)
  const [citazione, setCitazione] = useState<Citazione | null>(null)
  const n = d.persone.indexOf(p)
  useTitolo(`${p.nome}: ${d.titolo}`)
  return (
    <ApriProva value={setCitazione}>
      <div className="non-stampare mb-6 flex flex-wrap items-center gap-x-6 gap-y-2">
        <Link to={`/r/${d.ricerca_id}/results`} className="collegamento mr-auto">Back to results</Link>
        <p className="piccolo text-tenue">{T.posto} {p.posto}{p.pari && `, ${T.pari}`} · {n + 1} of {d.persone.length}</p>
        <nav aria-label="People" className="flex gap-2">
          <Vicina d={d} n={n - 1}>Previous</Vicina><Vicina d={d} n={n + 1}>Next</Vicina>
        </nav>
      </div>
      <div className="grid gap-x-12 gap-y-10 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <Scheda p={p} lingua={d.lingua} giudizio={g} />
        <aside className="self-start lg:sticky lg:top-6"><PannelloValutazione g={g} nome={p.nome} /></aside>
      </div>
      <PannelloProva ricercaId={d.ricerca_id} finto={finto} citazione={citazione} chiudi={() => setCitazione(null)} />
    </ApriProva>
  )
}

function Vicina({ d, n, children }: { d: Dossier; n: number; children: string }) {
  const p = d.persone[n]
  if (!p) return <span className="bottone bottone-basso opacity-40" aria-disabled="true">{children}</span>
  return <Link className="bottone bottone-basso" to={`/r/${d.ricerca_id}/results/${p.id}`} aria-label={`${children}: ${p.nome}`}>{children}</Link>
}

function Provvisoria({ persona }: { persona: string }) {
  const { r, quadro, attiva } = useContesto()
  const { dati, errore, ricarica } = useDati(() => api.persona(r.id, persona), `${r.id}/${persona}`)
  const [citazione, setCitazione] = useState<Citazione | null>(null)
  const nome = dati?.scheda.nome ?? 'Person'
  useTitolo(`${nome}: ${r.titolo}`)
  // Si rilegge quando un turno su questa persona finisce, non a ogni evento.
  const segno = JSON.stringify(r.persone.find((x) => x.id === persona)?.turni.length ?? 0) + (r.persone.find((x) => x.id === persona)?.stato ?? '')
  useEffect(() => { void ricarica() }, [segno, ricarica])
  if (!dati) {
    if (errore?.stato === 404) return <Assente ricerca={r.id} />
    return errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa />
  }
  const messaggi = quadro?.messaggi.filter((m) => m.persona === persona) ?? []
  return (
    <ApriProva value={setCitazione}>
      <Link to={`/r/${r.id}/run`} className="collegamento">Back to the run</Link>
      <div className="mt-5 mb-7 flex items-baseline gap-2.5 rounded-lg border border-filo bg-piano px-4 py-3" role="status">
        <Icona forma={dati.stato === 'valida' ? 'pieno' : attiva && dati.stato === 'in_lista' ? 'attesa' : 'vuoto'} className={`translate-y-0.5 ${dati.stato === 'valida' ? 'text-fonte' : attiva && dati.stato === 'in_lista' ? 'text-vivo' : 'text-tenue'}`} />
        <p>
          {dati.stato === 'valida' ? 'Qualifies for the dossier.' : dati.stato === 'non_valida' ? <>Does not enter the dossier. <span lang={r.lingua ?? undefined}>{dati.motivo}</span></>
            : attiva ? 'What is known so far. It can still change.' : 'The examination of this person was not completed. This is what was known.'}
        </p>
      </div>
      <div className="grid gap-x-12 gap-y-10 lg:grid-cols-[minmax(0,1fr)_24rem]">
        <Scheda p={dati.scheda} lingua={r.lingua ?? 'en'} />
        <aside aria-labelledby="scambi" className="piano self-start px-5 py-5 lg:sticky lg:top-6">
          <h2 id="scambi" className="titolo-2">Exchanges about this person</h2>
          <Scambi messaggi={messaggi} lingua={r.lingua} conNome={false} vuoto={attiva ? 'No messages between agents yet.' : 'The agents had nothing to discuss.'} />
        </aside>
      </div>
      <PannelloProva ricercaId={r.id} finto={r.finto} citazione={citazione} chiudi={() => setCitazione(null)} />
    </ApriProva>
  )
}

function Assente({ ricerca }: { ricerca: string }) {
  return (
    <div>
      <h1 className="titolo-1">This person is not here</h1>
      <p className="mt-3 max-w-[40rem] text-tenue">They may have asked to be removed, or the link belongs to another search.</p>
      <Link to={`/r/${ricerca}`} className="bottone mt-6">Back to the search</Link>
    </div>
  )
}
