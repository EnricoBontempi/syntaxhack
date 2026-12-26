import { useState } from 'react'

import { api } from '../api'
import { Dialogo } from '../componenti/Dialogo'
import { InLista } from '../componenti/InLista'
import { Icona, Segno, StatoDellaFonte } from '../componenti/Segni'
import { ErroreCampo } from '../componenti/Stati'
import { raccontoEvento } from '../eventi'
import { costoIgnoto, dollari, durata, numero, plurale } from '../formato'
import { testoErrore, useOra } from '../ganci'
import { motivoTurno, testiDi } from '../testi'
import { FONTI, type Evento, type Ricerca } from '../tipi'

const T = testiDi('en')

const PASSI: [string, string, string][] = [
  ['fonti', 'Search', 'Searching papers and theses'],
  ['unione', 'Match', 'Matching profiles of the same person'],
  ['lettura', 'Read', 'Reading the abstracts'],
  ['scrematura', 'Shortlist', 'Building the shortlist'],
  ['esame', 'Examine', 'Examining people one by one'],
  ['redazione', 'Write', 'Writing the dossier'],
]

export function Avanzamento({ ricerca: r, eventi, collegato, ricarica }: {
  ricerca: Ricerca; eventi: Evento[]; collegato: boolean; ricarica: () => Promise<void>
}) {
  const posto = PASSI.findIndex(([codice]) => codice === r.passo)
  const titolo = r.fermata && r.passo !== 'redazione' ? 'Stopping, then writing the dossier'
    : posto >= 0 ? PASSI[posto]![2] : 'Waiting for its turn to start'
  return (
    <div className="colonna py-12 md:py-16">
      <p className="text-tenue">{r.titolo}</p>
      <div className="mt-2 grid gap-x-16 gap-y-8 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div>
          <h1 className="titolo-1" aria-live="polite">{titolo}</h1>
          <p className="mt-4 max-w-[38rem] text-tenue">
            {r.fermata
              ? 'No new work is started. What has already been completed becomes a partial dossier.'
              : posto < 0
                ? 'Two searches run at the same time. This one starts as soon as there is room.'
                : 'This can take tens of minutes. You can close this page: the search goes on, and you will find it on the home page.'}
          </p>
        </div>
        <Conto r={r} ricarica={ricarica} />
      </div>
      <Passi posto={posto} />
      {!collegato && (
        <p className="piccolo mt-6 text-avviso" role="status">
          <Segno forma="errore">Live updates are interrupted. Reconnecting…</Segno>
        </p>
      )}
      <div className="mt-14 grid gap-x-16 gap-y-14 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <Fonti r={r} />
        <Numeri r={r} />
      </div>
      <InLista r={r} />
      <div className="mt-14 grid gap-x-16 gap-y-14 lg:grid-cols-2">
        <NonSvolti r={r} />
        <Attivita eventi={eventi} r={r} />
      </div>
    </div>
  )
}

function Passi({ posto }: { posto: number }) {
  return (
    <ol className="mt-10 grid grid-cols-2 gap-x-3 gap-y-4 sm:grid-cols-3 lg:grid-cols-6" aria-label="Stages">
      {PASSI.map(([codice, nome], n) => {
        const [fatto, ora] = [n < posto, n === posto]
        return (
          <li
            key={codice} aria-current={ora ? 'step' : undefined}
            className={`border-t-2 pt-2 ${fatto || ora ? 'border-accento' : 'border-filo text-tenue'} ${ora ? 'font-semibold' : ''}`}
          >
            <span className="inline-flex items-baseline gap-1.5">
              {ora && <Icona forma="attesa" className="translate-y-0.5 text-accento" />}
              {nome}
            </span>
            <span className="piccolo block font-normal text-tenue">{fatto ? 'Done' : ora ? 'Now' : 'To do'}</span>
          </li>
        )
      })}
    </ol>
  )
}

function Conto({ r, ricarica }: { r: Ricerca; ricarica: () => Promise<void> }) {
  const ora = useOra(true)
  const { spesa } = r
  const tetto = spesa.tetto_usd ?? 0
  const ignoto = costoIgnoto(spesa)
  return (
    <section aria-label="Time and cost" className="self-end border-t-2 border-inchiostro pt-3">
      <dl className="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1">
        <dt className="text-tenue">Time so far</dt>
        <dd className="tabular-nums">{durata(r.confermata ?? r.creata, ora)}</dd>
        <dt className="text-tenue">Spent{spesa.stimato && ' (estimated)'}</dt>
        <dd className="tabular-nums">{dollari(spesa.speso_usd)} of {dollari(tetto)}</dd>
        {ignoto && (
          <>
            <dt className="text-avviso">Unknown cost</dt>
            <dd className="text-avviso">up to {ignoto}</dd>
          </>
        )}
      </dl>
      <div className="mt-2.5 h-1 bg-filo" aria-hidden="true">
        <div className="h-full bg-accento" style={{ width: `${tetto ? Math.min(100, (spesa.speso_usd / tetto) * 100) : 0}%` }} />
      </div>
      {!r.fermata && <Ferma id={r.id} ricarica={ricarica} />}
    </section>
  )
}

function Ferma({ id, ricarica }: { id: string; ricarica: () => Promise<void> }) {
  const [aperto, setAperto] = useState(false)
  const [invio, setInvio] = useState(false)
  const [errore, setErrore] = useState('')
  const ferma = async () => {
    setInvio(true)
    try {
      await api.ferma(id)
      setAperto(false)
      await ricarica()
    } catch (e) {
      setErrore(testoErrore(e))
    }
    setInvio(false)
  }
  return (
    <>
      <button type="button" className="bottone bottone-basso mt-4 w-full" onClick={() => setAperto(true)}>
        Stop and write the dossier
      </button>
      <Dialogo aperto={aperto} chiudi={() => setAperto(false)} etichetta="ferma-titolo" className="finestra">
        <h2 id="ferma-titolo" className="titolo-2">Stop this search?</h2>
        <p className="mt-3">
          The dossier will hold only the people examined so far, and will say that it is partial.
          A stopped search cannot be restarted.
        </p>
        {errore && <div role="alert"><ErroreCampo id="errore-ferma">{errore}</ErroreCampo></div>}
        <div className="mt-6 flex flex-wrap gap-3">
          <button type="button" className="bottone bottone-primo" disabled={invio} onClick={() => void ferma()}>
            {invio ? 'Stopping…' : 'Stop and write'}
          </button>
          <button type="button" className="bottone" onClick={() => setAperto(false)}>Keep searching</button>
        </div>
      </Dialogo>
    </>
  )
}

function Fonti({ r }: { r: Ricerca }) {
  const requisiti = r.requisiti.filter((q) => q.verificabile && !q.rifiutato)
  return (
    <section aria-labelledby="fonti">
      <h2 id="fonti" className="titolo-2">Requirements and sources</h2>
      <table className="tabella impilata mt-4">
        <thead>
          <tr><th scope="col">Requirement</th><th scope="col" className="w-40">Papers</th><th scope="col" className="w-40">Theses</th></tr>
        </thead>
        <tbody>
          {requisiti.map((q) => (
            <tr key={q.id}>
              <th scope="row" className="!font-normal">
                <span lang={r.lingua ?? undefined}>{q.testo}</span>
                <span className="piccolo block text-tenue">{q.tipo === 'indispensabile' ? 'Essential' : 'Secondary'}</span>
              </th>
              {FONTI.map((f) => {
                const x = r.stati.find((s) => s.requisito_id === q.id && s.fonte === f)
                return (
                  <td key={f} data-nome={T.fonti[f]}>
                    {x ? (
                      <span>
                        <StatoDellaFonte stato={x.stato} t={T} />
                        {x.lavori > 0 && <span className="piccolo block text-tenue">{T.lavori(x.lavori)}{x.stato === 'non_trovato' && `, ${T.senza_prove}`}</span>}
                      </span>
                    ) : <span className="text-tenue">Waiting</span>}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
      {r.archivi_guasti.length > 0 && (
        <p className="piccolo mt-3">
          <Segno forma="errore" tono="text-errore">Not every thesis archive answered</Segno>{' '}
          The search goes on with the others. The dossier will name the missing ones.
        </p>
      )}
    </section>
  )
}

function Numeri({ r }: { r: Ricerca }) {
  const { unione: u, letture: l } = r
  const esaminate = r.persone.filter((p) => p.stato !== 'in_lista').length
  const righe: [string, string | null, string?][] = [
    ['People found', u && numero(u.persone)],
    ['Profiles matched', u && numero(u.certe + u.probabili), u ? `${u.certe} certain, ${u.probabili} probable` : ''],
    ['Kept apart, but flagged', u && numero(u.segnalate), 'compatible name, not enough clues'],
    ['Papers read', l.paper && numero(l.paper.lavori), l.paper ? plurale(l.paper.estratti, 'useful extract', 'useful extracts') : ''],
    ['Theses read', l.tesi && numero(l.tesi.lavori), l.tesi ? plurale(l.tesi.estratti, 'useful extract', 'useful extracts') : ''],
    ['On the shortlist', r.persone.length ? numero(r.persone.length) : null],
    ['Examined so far', r.persone.length ? numero(esaminate) : null],
  ]
  return (
    <section aria-labelledby="numeri">
      <h2 id="numeri" className="titolo-2">So far</h2>
      <dl className="mt-4 border-t border-bordo">
        {righe.map(([nome, valore, nota]) => (
          <div key={nome} className="grid grid-cols-[1fr_auto] gap-x-4 border-b border-filo py-2">
            <dt>{nome}{valore && nota && <span className="piccolo block text-tenue">{nota}</span>}</dt>
            <dd className="tabular-nums">{valore ?? <span className="text-tenue">not yet</span>}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

const AGENTI: Record<string, string> = {
  requisiti: 'Requirements', fonte_paper: 'Reading papers', fonte_tesi: 'Reading theses',
  unione: 'Matching profiles', scrematura: 'Shortlist', competenza: 'Competence',
  percorso: 'Career', scettico: 'Skeptic', redazione: 'Writing',
}

function NonSvolti({ r }: { r: Ricerca }) {
  const saltati = [
    ...r.turni.map((t) => ({ ...t, chi: '' })),
    ...r.persone.flatMap((p) => p.turni.map((t) => ({ ...t, chi: p.nome }))),
  ].filter((t) => t.stato === 'non_svolto')
  return (
    <section aria-labelledby="saltati">
      <h2 id="saltati" className="titolo-2">Steps not completed</h2>
      {saltati.length === 0 ? <p className="mt-3 text-tenue">None so far.</p> : (
        <ul className="mt-4 border-t border-bordo">
          {saltati.map((t) => (
            <li key={`${t.chi}${t.agente}${t.giro}`} className="border-b border-filo py-2">
              <Segno forma="errore" tono="text-errore">{AGENTI[t.agente] ?? 'Step'}</Segno>
              {t.chi && `, ${t.chi}`}: {motivoTurno(t.motivo)}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function Attivita({ eventi, r }: { eventi: Evento[]; r: Ricerca }) {
  const righe = eventi.map((e) => ({ quando: e.quando, testo: raccontoEvento(e, r) }))
    .filter((x) => x.testo).slice(0, 8)
  if (!righe.length) return null
  return (
    <section aria-labelledby="attivita">
      <h2 id="attivita" className="titolo-2">Latest activity</h2>
      <ol className="mt-4 border-t border-bordo">
        {righe.map((x, n) => (
          <li key={`${x.quando}${n}${x.testo}`} className="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-3 border-b border-filo py-2">
            <time dateTime={x.quando} className="piccolo pt-0.5 text-tenue tabular-nums">
              {new Date(x.quando).toLocaleTimeString('en-GB')}
            </time>
            <span>{x.testo}</span>
          </li>
        ))}
      </ol>
    </section>
  )
}
