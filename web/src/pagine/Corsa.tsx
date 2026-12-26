import { useState, type ReactNode } from 'react'
import { Link } from 'react-router'

import { ARCHIVI } from '../agenti'
import { Mappa } from '../componenti/Mappa'
import { PannelloAgente } from '../componenti/PannelloAgente'
import { Registro } from '../componenti/Registro'
import { Scambi } from '../componenti/Scambi'
import { Icona, Segno, type Forma } from '../componenti/Segni'
import { Attesa } from '../componenti/Stati'
import { inFila, motivoArchivio, PASSI_MOTORE } from '../eventi'
import { costoIgnoto, dollari, durata, millesimi, numero, plurale } from '../formato'
import { useOra } from '../ganci'
import { PARZIALE } from '../testi'
import type { Agente, Archivio, LavoroInCorso, PersonaInLista, Quadro, Ricerca } from '../tipi'
import { Ferma, useContesto } from './Ricerca'

type Scheda = 'attivita' | 'scambi' | 'fonti'

/** La ricerca mentre lavora, e com'è andata quando è finita. */
export function Corsa() {
  const { r, quadro, eventi, altri, caricaPrima, ricarica, attiva } = useContesto()
  const adesso = useOra(attiva)
  const [agente, setAgente] = useState<Agente | null>(null)
  const [scheda, setScheda] = useState<Scheda>('attivita')
  if (!quadro) return <Attesa testo="Reading the activity…" />
  const schede: [Scheda, string][] = [
    ['attivita', 'Activity'], ['scambi', `Exchanges (${quadro.messaggi.length})`], ['fonti', 'Sources'],
  ]
  return (
    <div>
      <Stato r={r} quadro={quadro} adesso={adesso} ricarica={ricarica} />
      <section aria-labelledby="agenti" className="piano mt-6 px-4 py-5 sm:px-6">
        <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-6">
          <h2 id="agenti" className="titolo-2">Agents</h2>
          <p className="piccolo text-tenue">Select one to see its work and messages.</p>
        </div>
        <Mappa quadro={quadro} r={r} apri={setAgente} adesso={adesso} />
      </section>
      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
        <Persone r={r} quadro={quadro} />
        <section aria-label="What happened" className="piano self-start px-4 py-5 sm:px-6">
          <div className="segmenti mb-4" role="tablist" aria-label="What happened">
            {schede.map(([id, nome]) => (
              <button key={id} type="button" role="tab" aria-selected={scheda === id} aria-controls="scheda-aperta" onClick={() => setScheda(id)}>{nome}</button>
            ))}
          </div>
          <div id="scheda-aperta" role="tabpanel" className="relative max-h-[44rem] overflow-y-auto pr-1" tabIndex={0}>
            {scheda === 'attivita' && <Registro eventi={eventi} r={r} altri={altri} caricaPrima={caricaPrima} />}
            {scheda === 'scambi' && (
              <Scambi
                messaggi={[...quadro.messaggi].reverse()} lingua={r.lingua}
                vuoto={attiva ? 'The agents have not exchanged messages yet. It happens while people are being examined.' : 'The agents did not exchange messages in this search.'}
              />
            )}
            {scheda === 'fonti' && <Fonti archivi={quadro.archivi} />}
          </div>
        </section>
      </div>
      <PannelloAgente scelto={agente} chiudi={() => setAgente(null)} quadro={quadro} eventi={eventi} r={r} adesso={adesso} />
    </div>
  )
}

function Stato({ r, quadro, adesso, ricarica }: { r: Ricerca; quadro: Quadro; adesso: number; ricarica: () => Promise<void> }) {
  const inizio = r.confermata ?? r.creata
  const fine = r.finita ? Date.parse(r.finita) : adesso
  const lavori = quadro.agenti.reduce((n, a) => n + a.attive.length, 0)
  const ignoto = costoIgnoto(r.spesa)
  const titolo = r.esito === 'completa' ? 'The dossier is ready' : r.esito === 'parziale' ? 'A partial dossier is ready'
    : r.fermata ? 'Stopping the search' : inFila(r) ? 'Waiting to start' : PASSI_MOTORE[r.passo] ?? 'Working'
  return (
    <section aria-label="Status" className="flex flex-wrap items-start justify-between gap-x-10 gap-y-5">
      <div className="min-w-0 flex-1 basis-80">
        {r.esito && r.stato !== 'finita' ? <h2 className="titolo-2">What was done before it ended</h2> : (
          <h1 className="titolo-1 flex items-baseline gap-3">
            {!r.esito && <Icona forma="attesa" className="!size-[0.7em] text-vivo" />}{titolo}
          </h1>
        )}
        {r.parziale.map((x) => <p key={x} className="mt-1.5 text-avviso">{PARZIALE[x]}</p>)}
        {inFila(r) && <p className="mt-1.5">Two searches can run at once. This one starts by itself when a place is free.</p>}
        {!r.esito && <p className="mt-1.5 text-tenue">You can leave this page: the search continues on the server.</p>}
        {r.stato === 'finita'
          ? <Link to={`/r/${r.id}/results`} className="bottone bottone-primo mt-4">View results</Link>
          : !r.esito && (
            <div className="mt-4">
              <Ferma r={r} ricarica={ricarica} etichetta="Stop the search" testo="No new work starts. What is already done becomes a partial dossier." />
            </div>
          )}
      </div>
      <dl className="flex flex-wrap gap-x-8 gap-y-3">
        <Dato nome={r.esito ? 'Took' : 'Elapsed'}>{durata(inizio, fine)}</Dato>
        {!r.esito && <Dato nome="Tasks running">{numero(lavori)}</Dato>}
        {r.unione && <Dato nome="People found">{numero(r.unione.persone)}</Dato>}
        <Dato nome="Spent">
          {r.finto ? 'Free demo' : `${dollari(r.spesa.speso_usd)} of ${dollari(r.spesa.tetto_usd ?? 0)}`}
          {!r.finto && ignoto && <span className="piccolo block text-tenue">plus up to {ignoto} not confirmed</span>}
        </Dato>
      </dl>
    </section>
  )
}

function Dato({ nome, children }: { nome: string; children: ReactNode }) {
  return (
    <div>
      <dt className="piccolo text-tenue">{nome}</dt>
      <dd className="mt-0.5 font-mono text-[1.05rem] tabular-nums">{children}</dd>
    </div>
  )
}

const PROVE: [Agente, string][] = [['competenza', 'Competence'], ['percorso', 'Career'], ['scettico', 'Skeptic']]

function Persone({ r, quadro }: { r: Ricerca; quadro: Quadro }) {
  const [tutte, setTutte] = useState(false)
  const aperti = quadro.agenti.flatMap((a) => a.attive.map((x) => ({ ...x, agente: a.id })))
  const toccate = (p: PersonaInLista) => p.stato !== 'in_lista' || p.turni.length > 0 || aperti.some((x) => x.persona === p.id)
  const prima = r.persone.filter(toccate)
  const dopo = r.persone.filter((p) => !toccate(p))
  const mostrate = tutte ? [...prima, ...dopo] : prima.length ? prima : dopo.slice(0, 5)
  return (
    <section aria-labelledby="persone" className="piano self-start px-4 py-5 sm:px-6">
      <h2 id="persone" className="titolo-2">{r.esito ? 'People examined' : 'People being examined'}</h2>
      {!r.persone.length && (
        <p className="mt-2 text-tenue">{r.esito ? 'No shortlist was made.' : 'Names appear here when the shortlist is ready. First the sources are searched and profiles are matched.'}</p>
      )}
      {r.persone.length > 0 && (
        <>
          <p className="piccolo mt-1 text-tenue">{prima.length} of {r.persone.length} on the shortlist{r.esito ? ' were' : ''} examined{r.esito ? '' : ' or in progress'}.</p>
          <ul className="mt-3 divide-y divide-filo">{mostrate.map((p) => <Persona key={p.id} p={p} r={r} aperti={aperti.filter((x) => x.persona === p.id)} />)}</ul>
          {dopo.length > 0 && prima.length > 0 && (
            <button type="button" className="bottone-testo mt-3" aria-expanded={tutte} onClick={() => setTutte(!tutte)}>
              {tutte ? 'Show only those examined' : `Show ${dopo.length} not examined`}
            </button>
          )}
        </>
      )}
    </section>
  )
}

function Persona({ p, r, aperti }: { p: PersonaInLista; r: Ricerca; aperti: (LavoroInCorso & { agente: Agente })[] }) {
  const esito: [Forma, string, string] = p.stato === 'valida' ? ['pieno', 'text-fonte', 'Qualifies']
    : p.stato === 'non_valida' ? ['vuoto', 'text-tenue', 'Left out'] : aperti.length ? ['attesa', 'text-vivo', 'In progress'] : ['vuoto', 'text-tenue', p.turni.length ? 'Waiting' : 'Not examined']
  return (
    <li className="relative py-3 hover:bg-rialzo">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <Link to={`/r/${r.id}/run/${p.id}`} className="font-semibold after:absolute after:inset-0">{p.nome}</Link>
        <span className="piccolo"><Segno forma={esito[0]} tono={esito[1]}>{esito[2]}</Segno></span>
      </div>
      {p.ente && <p className="piccolo text-tenue">{p.ente}</p>}
      {p.stato === 'non_valida' && <p className="piccolo mt-1" lang={r.lingua ?? undefined}>{p.motivo}</p>}
      {(p.turni.length > 0 || aperti.length > 0) && (
        <ul className="piccolo mt-1.5 flex flex-wrap gap-x-5 gap-y-1">
          {PROVE.map(([agente, nome]) => {
            const suo = p.turni.filter((t) => t.agente === agente)
            const vivo = aperti.some((x) => x.agente === agente)
            const mancato = suo.at(-1)?.stato === 'non_svolto'
            const [forma, tono, detto]: [Forma, string, string] = vivo ? ['attesa', 'text-vivo', 'working'] : mancato ? ['errore', 'text-avviso', 'not completed']
              : suo.length ? ['pieno', 'text-fonte', suo.length > 1 ? `${suo.length} rounds` : 'done'] : ['vuoto', 'text-tenue', 'waiting']
            return (
              <li key={agente} className="inline-flex items-baseline gap-1.5">
                <Icona forma={forma} className={`translate-y-0.5 ${tono}`} />{nome}<span className="text-tenue">{detto}</span>
              </li>
            )
          })}
        </ul>
      )}
    </li>
  )
}

function Fonti({ archivi }: { archivi: Archivio[] }) {
  if (!archivi.length) return <p className="py-6 text-tenue">No archive has been contacted yet.</p>
  return (
    <ul className="divide-y divide-filo">
      {archivi.map((a) => {
        const rotto = a.fallite > 0 && a.riuscite === 0
        return (
          <li key={a.id} className="py-4">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4">
              <p className="font-semibold">{ARCHIVI[a.id] ?? a.id}</p>
              <p className="piccolo">
                {rotto ? <Segno forma="errore" tono="text-errore">Not answering</Segno>
                  : a.fallite ? <Segno forma="mezzo" tono="text-avviso">Partly answering</Segno> : <Segno forma="pieno" tono="text-fonte">Answering</Segno>}
              </p>
            </div>
            <p className="piccolo mt-1 text-tenue">
              {plurale(a.riuscite, 'request', 'requests')} answered{a.da_cache > 0 && ` (${a.da_cache} from the local copy)`}, {plurale(a.schede, 'record', 'records')} received
              {a.ms_medio !== null && `, ${millesimi(a.ms_medio)} on average`}.
            </p>
            {(a.fallite > 0 || a.riprove > 0 || a.non_partite > 0) && (
              <p className="piccolo mt-1 text-avviso">
                {[a.fallite && `${a.fallite} failed${a.ultimo_errore ? ` (${motivoArchivio(a.ultimo_errore)})` : ''}`,
                  a.riprove && plurale(a.riprove, 'retry', 'retries'), a.non_partite && `${a.non_partite} not sent`].filter(Boolean).join(', ')}.
              </p>
            )}
          </li>
        )
      })}
    </ul>
  )
}

