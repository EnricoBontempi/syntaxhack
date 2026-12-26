import { useState, type ReactNode } from 'react'

import { conPaese, data } from '../formato'
import { PARERI_UMANI, T } from '../testi'
import { FONTI, type Dubbio, type ParereUmano, type Prova, type RigaRequisito, type Scheda as Dati, type Voce } from '../tipi'
import type { Giudizio } from '../valutazioni'
import { apribile } from './PannelloProva'
import { Richiami } from './Richiami'
import { Esito, Icona, Parere, Segno, StatoDellaFonte } from './Segni'
import { Avviso } from './Stati'

type Cita = (ids: string[]) => ReactNode

/** Una persona, nell'ordine del contratto (sezione 5). Fonte, agente e giudizio umano restano distinti. */
export function Scheda({ p, lingua, giudizio, titolo: Titolo = 'h1' }: { p: Dati; lingua: string; giudizio?: Giudizio; titolo?: 'h1' | 'h2' }) {
  const cita: Cita = (ids) => <Richiami ids={ids} prove={p.prove} persona={p.nome} />
  const incerti = [p.identita, ...p.requisiti.map((r) => r.scettico)].filter((x) => x?.valore === 'non_posso_stabilirlo').length
  return (
    <article aria-labelledby={`${p.id}-nome`}>
      <header>
        <Titolo id={`${p.id}-nome`} className="titolo-1" tabIndex={-1}>{p.nome}</Titolo>
        <p className="mt-2 text-tenue">
          {conPaese(p.enti[0], 'en')}
          {p.orcid && <>{p.enti[0] && ' · '}<a className="collegamento" href={p.orcid} target="_blank" rel="noreferrer noopener">ORCID {p.orcid.split('/').pop()}</a></>}
        </p>
        {p.ruolo && <p className="mt-3" lang={lingua}>{p.ruolo.testo} {cita(p.ruolo.prove)}</p>}
        {p.fase && <p className="mt-1"><span className="text-tenue">{T.fase}:</span> <span lang={lingua}>{p.fase.testo}</span> {cita(p.fase.prove)}</p>}
      </header>
      {p.unione.esito === 'probabile' && (
        <div className="mt-6">
          <Avviso titolo={T.avviso_titolo}>
            <p>{T.avviso_testo}</p>
            <p className="mt-2 font-semibold">{T.indizi}</p>
            <ul className="list-disc pl-5" lang={lingua}>{p.unione.indizi.map((i) => <li key={i}>{i}</li>)}</ul>
          </Avviso>
        </div>
      )}
      {p.perche_lei.length > 0 && (
        <Sezione titolo={T.perche} di="agente">
          <div className="space-y-2 text-[1.08rem]" lang={lingua}>
            {p.perche_lei.map((v) => <Affermazione key={v.valore + v.testo} v={v} cita={cita} />)}
          </div>
        </Sezione>
      )}
      <Sezione titolo={T.esiti_titolo}>
        <p className="mb-4 text-tenue" lang={lingua}>{p.ingresso}</p>
        <ul className="space-y-3">
          {p.requisiti.map((r) => <Requisito key={r.requisito_id} r={r} p={p} lingua={lingua} cita={cita} giudizio={giudizio} />)}
        </ul>
      </Sezione>
      <Sezione titolo={T.dubbi} di="agente">
        {p.dubbi.length
          ? <div className="space-y-3">{p.dubbi.map((d, n) => <UnDubbio key={n} d={d} lingua={lingua} cita={cita} />)}</div>
          : <p>{T.nessun_dubbio}{incerti > 0 && ` ${T.da_stabilire(incerti)}`}</p>}
        <NuoveProve p={p} lingua={lingua} />
      </Sezione>
      <Sezione titolo={T.unione} di="agente">
        <p lang={lingua}>{p.unione.esito === 'probabile' ? <Segno forma="mezzo" tono="text-avviso font-semibold"><span lang="en">{T.avviso_titolo}</span></Segno> : p.unione.testo}</p>
        {p.unione.note.map((n) => <p key={n} className="mt-1.5" lang={lingua}>{n}</p>)}
        {p.identita && (
          <div className="mt-2">
            <span className="text-tenue">{T.identita}:</span> <Parere valore={p.identita.valore} />
            <p className="piccolo text-tenue" lang={lingua}>{p.identita.motivo}</p>
          </div>
        )}
      </Sezione>
      <Sezione titolo={T.mobilita} di="agente">
        {p.mobilita.length
          ? <ul className="space-y-1.5" lang={lingua}>{p.mobilita.map((v) => <li key={v.testo}><Affermazione v={v} cita={cita} /></li>)}</ul>
          : <p lang={lingua}>{p.nessuna_mobilita}</p>}
      </Sezione>
      {p.da_citare && (
        <Sezione titolo={T.citare} di="agente">
          <p><cite className="font-semibold not-italic">{p.da_citare.titolo}</cite>, {data(p.da_citare.data)} {cita(p.da_citare.prove)}</p>
          <p className="mt-1" lang={lingua}>{p.da_citare.testo}</p>
          <Copia riga={`“${p.da_citare.titolo}” (${p.da_citare.data.slice(0, 4)}), ${p.da_citare.url}`} />
        </Sezione>
      )}
      {p.prove.length > 0 && <Sezione titolo={T.prove} di="fonte"><ElencoProve prove={p.prove} /></Sezione>}
    </article>
  )
}

const ORIGINI = {
  fonte: ['pieno', 'text-fonte', 'Source'], agente: ['attesa', 'text-vivo', 'Agent'], umano: ['bandiera', 'text-umano', 'You'],
} as const

/** Da dove viene ciò che si legge: una fonte, un agente, una persona. */
export function Origine({ di }: { di: keyof typeof ORIGINI }) {
  const [forma, tono, nome] = ORIGINI[di]
  return <span className={`piccolo inline-flex items-center gap-1.5 font-medium ${tono}`}><Icona forma={forma} />{nome}</span>
}

function Sezione({ titolo, di, children }: { titolo: string; di?: keyof typeof ORIGINI; children: ReactNode }) {
  return (
    <section className="mt-9 border-t border-filo pt-5">
      <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 className="titolo-2">{titolo}</h2>{di && <Origine di={di} />}
      </div>
      {children}
    </section>
  )
}

const Affermazione = ({ v, cita }: { v: Voce; cita: Cita }) => <p>{v.testo} {cita(v.prove)}</p>

function Requisito({ r, p, lingua, cita, giudizio }: { r: RigaRequisito; p: Dati; lingua: string; cita: Cita; giudizio: Giudizio | undefined }) {
  const sue = r.prove.map((id) => p.prove.find((x) => x.id === id)).filter((x) => x !== undefined)
  return (
    <li className="piano intero px-4 py-4 sm:px-5" data-requisito={r.requisito_id}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h3 className="titolo-3 min-w-0 flex-1 basis-64" lang={lingua}>{r.testo}</h3>
        <Esito esito={r.esito} mancante={r.motivo_mancante} />
      </div>
      <p className="piccolo mt-0.5 text-tenue">{T[r.tipo]}</p>
      {sue.length > 0 && (
        <div className="mt-3 space-y-2.5">
          <Origine di="fonte" />
          {sue.map((x) => (
            <blockquote key={x.id} className="estratto">
              <span lang="">“{x.estratto}”</span> {cita([x.id])}
              <span className="piccolo block text-tenue">{x.titolo}, {x.data_fonte.slice(0, 4)}</span>
            </blockquote>
          ))}
        </div>
      )}
      {(r.motivo || r.scettico || r.nota) && (
        <div className="mt-3.5 space-y-1">
          <Origine di="agente" />
          {r.motivo && <p><span className="text-tenue">Competence:</span> <span lang={lingua}>{r.motivo}</span></p>}
          {r.scettico && <p><span className="text-tenue">Skeptic:</span> <Parere valore={r.scettico.valore} />. <span lang={lingua}>{r.scettico.motivo}</span></p>}
          {r.nota && <p className="text-avviso" lang={lingua}>{r.nota}</p>}
        </div>
      )}
      <p className="piccolo mt-3 flex flex-wrap gap-x-6 gap-y-1">
        {FONTI.map((f) => <span key={f} className="inline-flex gap-1.5"><span className="text-tenue">{T.fonti[f]}</span> <StatoDellaFonte stato={r.fonti[f] ?? 'non_cercato'} /></span>)}
      </p>
      {giudizio && <SulRequisito r={r} g={giudizio} />}
    </li>
  )
}

function SulRequisito({ r, g }: { r: RigaRequisito; g: Giudizio }) {
  const mio = g.v.requisiti[r.requisito_id] ?? { parere: '', nota: '' }
  const [aperto, setAperto] = useState(!!mio.nota)
  const scegli = (x: ParereUmano) => g.suRequisito(r.requisito_id, { parere: mio.parere === x ? '' : x })
  return (
    <div className="mt-4 border-t border-filo pt-3">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <Origine di="umano" />
        <div className="segmenti" role="group" aria-label={`Your opinion on “${r.testo}”`}>
          {Object.entries(PARERI_UMANI).map(([id, nome]) => (
            <button key={id} type="button" aria-pressed={mio.parere === id} onClick={() => scegli(id as ParereUmano)}>{nome}</button>
          ))}
        </div>
        {!aperto && <button type="button" className="bottone-testo" onClick={() => setAperto(true)}>Add a note</button>}
      </div>
      {aperto && (
        <textarea
          className="campo piccolo mt-2.5" rows={2} maxLength={1000} placeholder="What would you check, and where?"
          aria-label={`Your note on “${r.testo}”`} value={mio.nota} autoFocus={!mio.nota}
          onChange={(e) => g.suRequisito(r.requisito_id, { nota: e.target.value })} onBlur={() => void g.salva()}
        />
      )}
    </div>
  )
}

function UnDubbio({ d, lingua, cita }: { d: Dubbio; lingua: string; cita: Cita }) {
  const aperto = d.stato === 'aperta'
  return (
    <div className={`piano intero px-4 py-4 sm:px-5 ${aperto ? 'border-avviso/60' : ''}`}>
      <p>
        {aperto ? <Segno forma="bandiera" tono="font-semibold text-avviso">{T.aperto}</Segno> : <Segno forma="pieno" tono="font-semibold text-fonte">{T.risolto}</Segno>}
        <span className="text-tenue"> · {T.oggetti[d.oggetto] ?? T.dubbio}{d.requisito && <>: <span lang={lingua}>{d.requisito}</span></>}</span>
      </p>
      <dl className="mt-2 grid gap-x-4 gap-y-1.5 sm:grid-cols-[7rem_minmax(0,1fr)]">
        <dt className="text-tenue">{T.dubbio}</dt><dd lang={lingua}>{d.motivo}</dd>
        <dt className="text-tenue">{T.risposta}</dt>
        <dd lang={lingua}>
          {d.risposta ? <><strong lang="en">{T.azioni[d.risposta.azione]}.</strong> {d.risposta.testo} {cita(d.risposta.prove)}</> : d.senza_risposta}
        </dd>
        <dt className="text-tenue">{T.come_finito}</dt>
        <dd><span lang={lingua}>{d.chiusura}</span> {[aperto && T.resta_aperto, aperto && d.oggetto === 'esito' && T.piu_prudente].filter(Boolean).join(' ')}</dd>
      </dl>
    </div>
  )
}

function NuoveProve({ p, lingua }: { p: Dati; lingua: string }) {
  if (!p.richieste.length) return null
  return (
    <div className="mt-4">
      <h3 className="titolo-3">{T.nuove_prove}</h3>
      <ul className="mt-1.5 space-y-1.5">
        {p.richieste.map((q, n) => (
          <li key={n}>
            <span lang={lingua}>{p.requisiti.find((r) => r.requisito_id === q.requisito_id)?.testo}: {q.cosa}</span>{' '}
            <span className="text-tenue">{T.fonti[q.fonte]},</span> <StatoDellaFonte stato={q.stato} />
          </li>
        ))}
      </ul>
    </div>
  )
}

function Copia({ riga }: { riga: string }) {
  const [esito, setEsito] = useState<'' | 'si' | 'no'>('')
  const copia = async () => {
    try {
      await navigator.clipboard.writeText(riga)
      setEsito('si')
      setTimeout(() => setEsito(''), 2500)
    } catch { setEsito('no') }
  }
  return (
    <div className="piano mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
      <p className="min-w-0 flex-1 basis-64 select-all [overflow-wrap:anywhere]">{riga}</p>
      <button type="button" className="non-stampare bottone bottone-basso" onClick={() => void copia()}>
        <span aria-live="polite">{esito === 'si' ? T.copiata : esito === 'no' ? T.copia_no : T.copia}</span>
      </button>
    </div>
  )
}

/** Tutte le prove della persona: chiuse a schermo, sempre stampate. */
function ElencoProve({ prove }: { prove: Prova[] }) {
  const [aperto, setAperto] = useState(false)
  const etichette = [...new Set(prove.map((p) => p.etichetta))]
  return (
    <>
      <button type="button" className="non-stampare bottone bottone-basso" aria-expanded={aperto} onClick={() => setAperto(!aperto)}>
        {aperto ? T.nascondi_prove : T.mostra_prove(etichette.length)}
      </button>
      <ol className={`mt-4 space-y-5 ${aperto ? '' : 'solo-stampa'}`}>
        {etichette.map((e) => {
          const sue = prove.filter((p) => p.etichetta === e)
          const x = sue[0]!
          return (
            <li key={e} className="intero">
              <p><strong className="dato text-fonte">[{e}]</strong> {x.titolo}, {data(x.data_fonte)}. <span className="text-tenue">{T.letta} {data(x.data_lettura)}.</span></p>
              {[...new Set(sue.map((p) => p.estratto))].map((testo) => <blockquote key={testo} lang="" className="estratto mt-1.5">“{testo}”</blockquote>)}
              <p className="piccolo mt-1.5 [overflow-wrap:anywhere]">
                {apribile(x.url) ? <a className="collegamento" href={x.url} target="_blank" rel="noreferrer noopener">{x.url}</a> : x.url}
              </p>
            </li>
          )
        })}
      </ol>
    </>
  )
}
