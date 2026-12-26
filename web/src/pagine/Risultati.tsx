import { useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { api } from '../api'
import { Confronto } from '../componenti/Confronto'
import { PannelloProva } from '../componenti/PannelloProva'
import { ApriProva, type Citazione } from '../componenti/Richiami'
import { Scheda } from '../componenti/Scheda'
import { Esito, Icona, Segno, StatoDellaFonte } from '../componenti/Segni'
import { Attesa, Avviso, MessaggioErrore } from '../componenti/Stati'
import { conPaese, costoIgnoto, data, dollari } from '../formato'
import { useDati } from '../ganci'
import { DECISIONI, PARZIALE, T } from '../testi'
import { FONTI, type Dossier, type Ricerca, type Scheda as Persona, type Valutazione } from '../tipi'
import { leggiValutazioni } from '../valutazioni'
import { useContesto } from './Ricerca'

type Note = Record<string, Valutazione>

export function Risultati() {
  const { r } = useContesto()
  const { dati, errore, ricarica } = useDati(async () => {
    const [d, v] = await Promise.all([api.dossier(r.id), leggiValutazioni(r.id)])
    return { d, note: v }
  }, r.id)
  const [citazione, setCitazione] = useState<Citazione | null>(null)
  if (!dati) return errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa testo="Opening the results…" />
  const { d, note } = dati
  return (
    <ApriProva value={setCitazione}>
      <Apertura d={d} r={r} note={note} />
      {d.persone.length > 0 ? <Elenco d={d} note={note} /> : <Vuoto d={d} r={r} />}
      <div className="mt-14 grid gap-x-12 gap-y-10 lg:grid-cols-[minmax(0,1fr)_24rem]">
        <Requisiti d={d} />
        <Limiti d={d} r={r} />
      </div>
      <div className="solo-stampa">
        {d.persone.map((p) => <div key={p.id} className="scheda-stampa"><Scheda p={p} lingua={d.lingua} titolo="h2" /></div>)}
      </div>
      <PannelloProva ricercaId={r.id} finto={r.finto} citazione={citazione} chiudi={() => setCitazione(null)} />
    </ApriProva>
  )
}

function Apertura({ d, r, note }: { d: Dossier; r: Ricerca; note: Note }) {
  const quante = d.persone.length
  const imbuto: [number, string][] = [
    [d.numeri.lavori_letti, T.numeri.lavori_letti], [d.numeri.persone_trovate, T.numeri.persone_trovate],
    [d.numeri.in_lista, T.numeri.in_lista], [d.numeri.esaminate, T.numeri.esaminate], [quante, T.numeri.nel_dossier],
  ]
  return (
    <header>
      <p className="solo-stampa">{d.titolo}{r.finto && ' · Demo data, invented people'}</p>
      <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-4">
        <div>
          <h1 className="titolo-1">{quante === 0 ? 'Nobody met the threshold' : quante === 1 ? '1 person with evidence' : `${quante} people with evidence`}</h1>
          <p className="mt-2 text-tenue">{T.creato} {data(d.creato)}</p>
        </div>
        <Esporta r={r} conNote={Object.keys(note).length > 0} />
      </div>
      {r.parziale.length > 0 && (
        <div className="mt-6">
          <Avviso titolo={T.parziale_titolo}>
            <p>{T.parziale}</p>
            <ul className="mt-1 list-disc pl-5">{r.parziale.map((x) => <li key={x}>{PARZIALE[x]}</li>)}</ul>
          </Avviso>
        </div>
      )}
      <dl className="mt-7 flex flex-wrap gap-x-10 gap-y-4 border-y border-filo py-4">
        {imbuto.map(([n, nome], i) => (
          <div key={nome} className="flex flex-col-reverse">
            <dt className="piccolo text-tenue">{nome}</dt>
            <dd className={`font-mono text-[1.5rem] leading-tight tabular-nums ${i === imbuto.length - 1 ? 'text-fonte' : ''}`}>{n}</dd>
          </div>
        ))}
      </dl>
    </header>
  )
}

function Esporta({ r, conNote }: { r: Ricerca; conNote: boolean }) {
  const [note, setNote] = useState(false)
  return (
    <div className="non-stampare">
      <div className="flex flex-wrap gap-2.5" role="group" aria-label="Export">
        <a className="bottone bottone-basso" href={api.esporta(r.id, 'md', note)} download>Markdown</a>
        <a className="bottone bottone-basso" href={api.esporta(r.id, 'csv', note)} download>CSV</a>
        <button type="button" className="bottone bottone-basso" onClick={() => window.print()}>{T.stampa}</button>
      </div>
      {conNote && (
        <label className="piccolo mt-2 flex min-h-8 items-center gap-2 text-tenue">
          <input type="checkbox" className="size-4 accent-umano" checked={note} onChange={(e) => setNote(e.target.checked)} />
          Add my reviews to Markdown and CSV
        </label>
      )}
    </div>
  )
}

type Ordine = 'motore' | 'nome' | 'dubbi' | 'mia'
const ORDINI: [Ordine, string][] = [
  ['motore', 'Requirements demonstrated'], ['dubbi', 'Fewest open doubts'], ['mia', 'My decision'], ['nome', 'Name'],
]
const aperti = (p: Persona) => p.dubbi.filter((x) => x.stato === 'aperta').length
const PESO: Record<string, number> = { contattare: 0, da_valutare: 1, '': 2, non_adatto: 3 }

/** Filtri, ordine e vista stanno nell'indirizzo: tornando da una persona si ritrova tutto. */
function Elenco({ d, note }: { d: Dossier; note: Note }) {
  const [scelte, setScelte] = useSearchParams()
  const leggi = (k: string) => scelte.get(k) ?? ''
  const segna = (k: string, v: string) => setScelte((s) => { if (v) s.set(k, v); else s.delete(k); return s }, { replace: true })
  const [testo, requisito, mio, ordine, vista] = [leggi('q'), leggi('covers'), leggi('review'), (leggi('sort') || 'motore') as Ordine, leggi('view')]
  const voci = useMemo(() => {
    const cercato = semplice(testo)
    const trovate = d.persone.filter((p) =>
      semplice(`${p.nome} ${p.enti.map((e) => e.nome).join(' ')}`).includes(cercato)
      && (!requisito || p.requisiti.some((x) => x.requisito_id === requisito && x.esito === 'dimostrato'))
      && (!mio || (note[p.id]?.decisione || 'nessuna') === mio))
    if (ordine === 'nome') trovate.sort((a, b) => a.nome.localeCompare(b.nome))
    if (ordine === 'dubbi') trovate.sort((a, b) => aperti(a) - aperti(b))
    if (ordine === 'mia') trovate.sort((a, b) => PESO[note[a.id]?.decisione ?? '']! - PESO[note[b.id]?.decisione ?? '']!)
    return trovate
  }, [d, note, testo, requisito, mio, ordine])
  const filtrato = testo || requisito || mio
  return (
    <section aria-labelledby="persone" className="mt-8">
      <h2 id="persone" className="sr-only">People</h2>
      <div className="non-stampare grid grid-cols-2 items-end gap-3 sm:flex sm:flex-wrap">
        <Campo nome="Find" id="cerca" largo="col-span-2 basis-44 grow sm:max-w-60">
          <input id="cerca" type="search" className="campo !min-h-10 !py-1.5" placeholder="Name or institution" value={testo} onChange={(e) => segna('q', e.target.value)} />
        </Campo>
        <Campo nome="Demonstrates" id="copre" largo="col-span-2 basis-56 grow sm:max-w-80">
          <select id="copre" className="campo" value={requisito} onChange={(e) => segna('covers', e.target.value)}>
            <option value="">Any requirement</option>
            {d.requisiti.filter((x) => x.verificabile).map((x) => <option key={x.id} value={x.id}>{x.testo}</option>)}
          </select>
        </Campo>
        <Campo nome="My review" id="mio">
          <select id="mio" className="campo" value={mio} onChange={(e) => segna('review', e.target.value)}>
            <option value="">Any</option>
            {Object.entries(DECISIONI).map(([id, nome]) => <option key={id} value={id}>{nome}</option>)}
            <option value="nessuna">Not decided</option>
          </select>
        </Campo>
        <Campo nome="Order by" id="ordine">
          <select id="ordine" className="campo" value={ordine} onChange={(e) => segna('sort', e.target.value === 'motore' ? '' : e.target.value)}>
            {ORDINI.map(([id, nome]) => <option key={id} value={id}>{nome}</option>)}
          </select>
        </Campo>
        <div className="segmenti justify-self-start sm:ml-auto" role="group" aria-label="View">
          <button type="button" aria-pressed={vista !== 'compare'} onClick={() => segna('view', '')}>List</button>
          <button type="button" aria-pressed={vista === 'compare'} onClick={() => segna('view', 'compare')}>Compare</button>
        </div>
      </div>
      <p className="piccolo mt-3 text-tenue" role="status">
        {filtrato ? `${voci.length} of ${d.persone.length} people. ` : ''}{ordine === 'motore' && `${T.regola} ${d.persone.some((p) => p.pari) ? T.a_pari : ''}`}
      </p>
      {voci.length === 0
        ? (
          <div className="piano mt-4 px-6 py-8">
            <p className="font-semibold">Nobody matches these filters.</p>
            <button type="button" className="bottone bottone-basso mt-3" onClick={() => setScelte({}, { replace: true })}>Clear the filters</button>
          </div>
        )
        : vista === 'compare'
          ? <Confronto d={d} persone={voci} />
          : <ol className="mt-4 space-y-3">{voci.map((p) => <Riga key={p.id} p={p} d={d} nota={note[p.id]} />)}</ol>}
    </section>
  )
}

const semplice = (x: string) => x.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()

function Campo({ nome, id, largo = '', children }: { nome: string; id: string; largo?: string; children: React.ReactNode }) {
  return <div className={`min-w-0 ${largo}`}><label htmlFor={id} className="piccolo mb-1 block text-tenue">{nome}</label>{children}</div>
}

function Riga({ p, d, nota }: { p: Persona; d: Dossier; nota: Valutazione | undefined }) {
  const dubbi = aperti(p)
  const essenziali = p.requisiti.filter((x) => x.tipo === 'indispensabile')
  const secondari = p.requisiti.filter((x) => x.tipo === 'secondario')
  return (
    <li className="scheda-persona piano intero relative grid gap-x-10 gap-y-4 px-5 py-5 hover:border-bordo lg:grid-cols-[minmax(0,19rem)_minmax(0,1fr)]">
      <div>
        <p className="piccolo text-tenue">{T.posto} {p.posto}{p.pari && `, ${T.pari}`}</p>
        <h3 className="titolo-2"><Link to={`/r/${d.ricerca_id}/results/${p.id}`} className="after:absolute after:inset-0">{p.nome}</Link></h3>
        <p className="piccolo mt-0.5 text-tenue">{conPaese(p.enti[0], 'en')}</p>
        {p.fase && <p className="piccolo mt-1" lang={d.lingua}>{p.fase.testo}</p>}
        <div className="mt-2.5 flex flex-wrap gap-2 empty:hidden">
          {nota?.decisione && <span className="etichetta border-umano/60 text-umano"><Icona forma="bandiera" /> {DECISIONI[nota.decisione]}</span>}
          {!nota?.decisione && nota && <span className="etichetta border-umano/60 text-umano"><Icona forma="bandiera" /> Has your notes</span>}
          {p.unione.esito === 'probabile' && <span className="etichetta text-avviso"><Icona forma="errore" /> {T.probabile}</span>}
          {dubbi > 0 && <span className="etichetta text-avviso"><Icona forma="bandiera" /> {T.dubbi_aperti(dubbi)}</span>}
        </div>
      </div>
      <ul className="grid content-start gap-x-8 gap-y-2 sm:grid-cols-2">
        {[...essenziali, ...secondari].map((x) => (
          <li key={x.requisito_id} className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-3 border-b border-filo pb-2">
            <span className="piccolo" lang={d.lingua}>{x.testo}{x.tipo === 'secondario' && <span className="text-tenue" lang="en"> (secondary)</span>}</span>
            <span className="piccolo"><Esito esito={x.esito} mancante={x.motivo_mancante} /></span>
          </li>
        ))}
      </ul>
    </li>
  )
}

function Vuoto({ d, r }: { d: Dossier; r: Ricerca }) {
  return (
    <div className="piano mt-8 px-5 py-6 sm:px-7">
      <h2 className="titolo-2">{T.vuoto_titolo}</h2>
      <p className="mt-2 max-w-[46rem]">{T.vuoto}</p>
      {d.escluse_dopo_esame.length > 0 && (
        <>
          <p className="mt-4 font-semibold">{T.motivi}</p>
          <ul className="list-disc pl-5" lang={d.lingua}>{d.escluse_dopo_esame.map((x) => <li key={x.motivo}>{x.motivo} ({x.persone})</li>)}</ul>
        </>
      )}
      <div className="non-stampare mt-5 flex flex-wrap gap-3">
        <Link className="bottone bottone-primo" to="/new" state={{ titolo: r.titolo, testo: r.testo, modo: r.modo, finto: r.finto }}>Adjust the brief and search again</Link>
        <Link className="bottone" to={`/r/${r.id}/results/left-out`}>{T.guarda_fuori}</Link>
      </div>
    </div>
  )
}

function Requisiti({ d }: { d: Dossier }) {
  const { fonti } = d
  return (
    <section aria-labelledby="applicati">
      <h2 id="applicati" className="titolo-2">Requirements applied</h2>
      <p className="mt-1.5 text-tenue">
        {T.giudizi[fonti.giudizio]} {T.archivi}: {FONTI.map((f) => `${T.fonti[f].toLowerCase()} in ${fonti.archivi[f].join(', ')}`).join('; ')}.
      </p>
      {fonti.guasti.map((g) => <p key={g} className="mt-1"><Segno forma="errore" tono="text-errore">{g} {T.guasti}</Segno></p>)}
      <table className="tabella impilata mt-3">
        <thead><tr><th scope="col">{T.requisito}</th>{FONTI.map((f) => <th key={f} scope="col" className="w-[9.5rem]">{T.fonti[f]}</th>)}</tr></thead>
        <tbody>
          {d.requisiti.map((q) => (
            <tr key={q.id}>
              <th scope="row" className="!font-normal">
                <span lang={d.lingua}>{q.testo}</span>
                <span className="piccolo block text-tenue">{T[q.tipo]}{!q.verificabile && <>. {T.non_verificabile}: <span lang={d.lingua}>{q.perche_no}</span></>}</span>
              </th>
              {FONTI.map((f) => {
                const x = fonti.stati[q.id]?.[f]
                return (
                  <td key={f} data-nome={T.fonti[f]}>
                    <span>
                      <StatoDellaFonte stato={x?.stato ?? 'non_cercato'} />
                      {!!x?.lavori && <span className="piccolo block text-tenue">{T.lavori(x.lavori)}{x.stato === 'non_trovato' && `, ${T.senza_prove}`}</span>}
                    </span>
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

function Limiti({ d, r }: { d: Dossier; r: Ricerca }) {
  const ignoto = costoIgnoto(d.spesa)
  return (
    <section aria-labelledby="limiti">
      <h2 id="limiti" className="titolo-2">{T.limiti}</h2>
      <ul className="mt-3 list-disc space-y-2 pl-5 marker:text-tenue" lang={d.lingua}>{d.limiti.map((x) => <li key={x}>{x}</li>)}</ul>
      <Link to={`/r/${r.id}/results/left-out`} className="non-stampare bottone bottone-basso mt-5">{T.fuori}</Link>
      <p className="piccolo mt-4 text-tenue">
        {r.finto ? 'This demo cost nothing.' : `${T.spesa}: ${dollari(d.spesa.speso_usd)}${d.spesa.stimato ? ` (${T.stimata})` : ''}${ignoto ? `, ${T.ignota(ignoto)}` : ''}.`}
      </p>
    </section>
  )
}
