import { useMemo, useState } from 'react'
import { Link } from 'react-router'

import { api } from '../api'
import { Dialogo } from '../componenti/Dialogo'
import { EtichettaDemo, StatoDellaRicerca } from '../componenti/Esiti'
import { Attesa, ErroreCampo, MessaggioErrore } from '../componenti/Stati'
import { Icona, type Forma } from '../componenti/Segni'
import { giornoEOra, plurale } from '../formato'
import { testoErrore, useDati, usePeriodico, useTitolo } from '../ganci'
import { inFila, PASSI_MOTORE } from '../eventi'
import type { Elenco, VoceElenco } from '../tipi'

type Filtro = 'tutte' | 'aperte' | 'concluse' | 'altre'
const FILTRI: [Filtro, string][] = [
  ['tutte', 'All'], ['aperte', 'Open'], ['concluse', 'With results'], ['altre', 'Without results'],
]
const alLavoro = (r: VoceElenco) => r.stato === 'requisiti' || r.stato === 'in_corso'
const aperta = (r: VoceElenco) => r.esito === null
const conRisultati = (r: VoceElenco) => r.stato === 'finita'

export function Casa() {
  const { dati, errore, ricarica } = useDati(api.elenco, 'elenco')
  useTitolo('')
  const attive = dati?.ricerche.filter(alLavoro) ?? []
  usePeriodico(() => void ricarica(), 3000, attive.length > 0)
  if (!dati) {
    if (errore?.stato === 401) return null
    return errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa testo="Loading your searches…" />
  }
  if (!dati.ricerche.length) return <Benvenuto />
  return (
    <div className="colonna py-8 md:py-12">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="titolo-1">Searches</h1>
        <Link to="/new" className="bottone bottone-primo">New search</Link>
      </div>
      {attive.length > 0 && (
        <section aria-labelledby="attive" className="mt-8">
          <h2 id="attive" className="titolo-3 text-tenue">Running now</h2>
          <ul className="mt-3 grid gap-3">{attive.map((r) => <Attiva key={r.id} r={r} />)}</ul>
        </section>
      )}
      <Storia elenco={dati} ricarica={ricarica} />
    </div>
  )
}

function Attiva({ r }: { r: VoceElenco }) {
  return (
    <li>
      <Link to={`/r/${r.id}`} className="piano flex flex-wrap items-center gap-x-6 gap-y-2 border-vivo/60 px-5 py-4 hover:border-vivo">
        <span className="min-w-0 flex-1 basis-64 font-semibold">{r.titolo}</span>
        <span className="inline-flex items-center gap-2 text-vivo">
          <Icona forma="attesa" /> {inFila(r) ? 'Waiting to start' : PASSI_MOTORE[r.passo] ?? 'Working'}
        </span>
        {r.finto && <EtichettaDemo />}
        <span className="font-semibold">Follow live</span>
      </Link>
    </li>
  )
}

function Storia({ elenco, ricarica }: { elenco: Elenco; ricarica: () => Promise<void> }) {
  const [testo, setTesto] = useState('')
  const [filtro, setFiltro] = useState<Filtro>('tutte')
  const [daTogliere, setDaTogliere] = useState<VoceElenco | null>(null)
  const voci = useMemo(() => {
    const cercato = testo.trim().toLowerCase()
    return elenco.ricerche.filter((r) =>
      !alLavoro(r) && r.titolo.toLowerCase().includes(cercato)
      && (filtro === 'tutte' || (filtro === 'aperte' ? aperta(r) : filtro === 'concluse' ? conRisultati(r) : !aperta(r) && !conRisultati(r))))
  }, [elenco, testo, filtro])
  const tutte = elenco.ricerche.filter((r) => !alLavoro(r)).length
  if (!tutte) return null
  return (
    <section aria-labelledby="storia" className="mt-10">
      <h2 id="storia" className="sr-only">Past searches</h2>
      <div className="flex flex-wrap items-center gap-3">
        <input
          type="search" className="campo max-w-[20rem]" placeholder="Find by role title" aria-label="Find a search by role title"
          value={testo} onChange={(e) => setTesto(e.target.value)}
        />
        <div className="segmenti" role="group" aria-label="Show">
          {FILTRI.map(([id, nome]) => (
            <button key={id} type="button" aria-pressed={filtro === id} onClick={() => setFiltro(id)}>{nome}</button>
          ))}
        </div>
        <p className="piccolo text-tenue" role="status">{voci.length === tutte ? plurale(tutte, 'search', 'searches') : `${voci.length} of ${tutte}`}</p>
      </div>
      {voci.length === 0
        ? (
          <div className="piano mt-5 px-6 py-10">
            <p className="font-semibold">No search matches.</p>
            <button type="button" className="bottone bottone-basso mt-3" onClick={() => { setTesto(''); setFiltro('tutte') }}>Clear the filters</button>
          </div>
        )
        : (
          <ul className="piano mt-5 divide-y divide-filo">
            {voci.map((r) => <Riga key={r.id} r={r} togli={elenco.ruolo === 'team' ? () => setDaTogliere(r) : undefined} />)}
          </ul>
        )}
      <Elimina voce={daTogliere} chiudi={() => setDaTogliere(null)} ricarica={ricarica} />
    </section>
  )
}

function Riga({ r, togli }: { r: VoceElenco; togli: (() => void) | undefined }) {
  return (
    <li className="relative flex flex-wrap items-center gap-x-6 gap-y-2 px-5 py-4 hover:bg-rialzo">
      <div className="min-w-0 flex-1 basis-72">
        <Link to={`/r/${r.id}`} className="font-semibold after:absolute after:inset-0">{r.titolo}</Link>
        <p className="piccolo mt-0.5 text-tenue">{racconto(r)}</p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {r.pronta && <span className="etichetta">Ready-made</span>}
        {r.finto && <EtichettaDemo />}
        <StatoDellaRicerca stato={r.stato} esito={r.esito} />
      </div>
      <time className="dato w-[7.5rem] text-tenue lg:text-right" dateTime={r.creata}>{giornoEOra(r.creata)}</time>
      {togli && (
        <button type="button" className="bottone-testo relative z-10" onClick={togli} aria-label={`Delete “${r.titolo}”`}>Delete</button>
      )}
    </li>
  )
}

function racconto(r: VoceElenco): string {
  if (r.nota) return r.nota
  if (r.stato === 'da_confermare') return 'Requirements read. Review them to start the search.'
  if (r.stato !== 'finita') return r.esito === 'annullata' ? 'Stopped before any result.' : 'No dossier was written.'
  const parti = [
    r.persone ? `${plurale(r.persone, 'person', 'people')} in the dossier` : 'Nobody met the threshold',
    `${r.esaminate ?? 0} examined out of ${r.trovate ?? 0} found`,
  ]
  if (r.valutate) parti.push(`${r.valutate} reviewed by you`)
  return parti.join(' · ')
}

function Elimina({ voce, chiudi, ricarica }: { voce: VoceElenco | null; chiudi: () => void; ricarica: () => Promise<void> }) {
  const [errore, setErrore] = useState('')
  const elimina = async () => {
    try {
      await api.cancella(voce!.id)
      setErrore('')
      await ricarica()
      chiudi()
    } catch (e) { setErrore(testoErrore(e)) }
  }
  return (
    <Dialogo aperto={voce !== null} chiudi={() => { setErrore(''); chiudi() }} etichetta="elimina-titolo" className="finestra">
      <h2 id="elimina-titolo" className="titolo-2">Delete this search?</h2>
      <p className="mt-2 text-tenue">“{voce?.titolo}” is removed with its dossier, evidence and your notes. This cannot be undone.</p>
      {errore && <div role="alert"><ErroreCampo id="errore-elimina">{errore}</ErroreCampo></div>}
      <div className="mt-6 flex flex-wrap gap-3">
        <button type="button" className="bottone bottone-fermo" onClick={() => void elimina()}>Delete search</button>
        <button type="button" className="bottone" onClick={chiudi}>Keep it</button>
      </div>
    </Dialogo>
  )
}

const TERNA: [Forma, string, string, string][] = [
  ['pieno', 'text-fonte', 'Source', 'The exact sentence, with a link to the paper or thesis it comes from.'],
  ['attesa', 'text-vivo', 'Agent', 'What an agent concluded from it, and what another agent objected.'],
  ['bandiera', 'text-umano', 'You', 'Your own judgement, kept apart from everything the engine wrote.'],
]

/** La prima volta: cosa succede e da dove si parte. */
function Benvenuto() {
  return (
    <div className="colonna grid items-center gap-x-16 gap-y-12 py-12 md:py-20 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
      <div>
        <h1 className="titolo-1 max-w-[18ch] !text-[clamp(2.1rem,1.5rem+2.6vw,3.5rem)]">Find people by what they have published</h1>
        <p className="mt-5 max-w-[34rem] text-[1.08rem] text-tenue">
          Paste a job description. Nine agents search papers and theses, check every requirement and
          challenge each other. You get ten people at most, each with evidence you can open.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link to="/new" className="bottone bottone-primo">New search</Link>
          <Link to="/new?demo=1" className="bottone">Try the demo</Link>
        </div>
        <p className="piccolo mt-4 text-tenue">The demo uses invented people and scripted answers. It costs nothing.</p>
      </div>
      <dl className="piano divide-y divide-filo">
        {TERNA.map(([forma, tono, nome, testo]) => (
          <div key={nome} className="grid grid-cols-[6.5rem_minmax(0,1fr)] gap-4 px-6 py-5">
            <dt className={`flex items-center gap-2 self-start font-semibold ${tono}`}><Icona forma={forma} /> {nome}</dt>
            <dd>{testo}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
