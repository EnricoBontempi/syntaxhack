import { useState, type ReactNode } from 'react'

import { conPaese, data } from '../formato'
import type { Testi } from '../testi'
import { FONTI, type Dubbio, type Prova, type Scheda, type Voce } from '../tipi'
import { apribile } from './PannelloProva'
import { Richiami } from './Richiami'
import { Esito, Parere, Segno, StatoDellaFonte } from './Segni'
import { Avviso } from './Stati'

type Cita = (ids: string[]) => ReactNode

/** Una persona, nell'ordine del contratto (sezione 5). */
export function SchedaPersona({ p, t }: { p: Scheda; t: Testi }) {
  const cita: Cita = (ids) => <Richiami ids={ids} prove={p.prove} persona={p.nome} t={t} />
  const incerti = [p.identita, ...p.requisiti.map((r) => r.scettico)]
    .filter((x) => x?.valore === 'non_posso_stabilirlo').length
  return (
    <article id={p.id} aria-labelledby={`${p.id}-nome`} className="scheda-persona mt-20 scroll-mt-20 border-t-2 border-inchiostro pt-5 lg:scroll-mt-6">
      <p className="text-tenue">{t.posto} {p.posto}{p.pari && `, ${t.pari}`}</p>
      <h2 id={`${p.id}-nome`} className="titolo-1 mt-0.5" tabIndex={-1}>{p.nome}</h2>
      <p className="mt-2 text-tenue">
        {conPaese(p.enti[0], t.lingua)}
        {p.orcid && (
          <>
            {p.enti[0] && ' · '}
            <a className="collegamento" href={p.orcid} target="_blank" rel="noreferrer noopener">ORCID {p.orcid.split('/').pop()}</a>
          </>
        )}
      </p>
      {p.unione.esito === 'probabile' && <Probabile p={p} t={t} />}
      <div className="mt-7">
        {(p.ruolo || p.fase) && (
          <Sezione titolo={t.chi}>
            {p.ruolo && <Affermazione v={p.ruolo} cita={cita} />}
            {p.fase && <p><span className="text-tenue">{t.fase}:</span> {p.fase.testo} {cita(p.fase.prove)}</p>}
          </Sezione>
        )}
        {p.perche_lei.length > 0 && (
          <Sezione titolo={t.perche}>
            <div className="space-y-1.5 text-[1.125rem] leading-snug">
              {p.perche_lei.map((v) => <Affermazione key={v.valore + v.testo} v={v} cita={cita} />)}
            </div>
          </Sezione>
        )}
        <Requisiti p={p} t={t} cita={cita} />
        <Sezione titolo={t.dubbi}>
          {p.dubbi.length ? p.dubbi.map((d, n) => <UnDubbio key={n} d={d} t={t} cita={cita} />) : <p>{t.nessun_dubbio}{incerti > 0 && ` ${t.da_stabilire(incerti)}`}</p>}
          <NuoveProve p={p} t={t} />
        </Sezione>
        <Sezione titolo={t.unione}>
          {p.unione.esito === 'probabile'
            ? <p><Segno forma="mezzo" tono="font-semibold">{t.avviso_titolo}</Segno></p>
            : <p>{p.unione.testo}</p>}
          {p.unione.note.map((n) => <p key={n} className="mt-1.5">{n}</p>)}
          {p.identita && (
            <div className="mt-1.5">
              <span className="text-tenue">{t.identita}:</span> <Parere valore={p.identita.valore} t={t} />
              <p className="piccolo text-tenue">{p.identita.motivo}</p>
            </div>
          )}
        </Sezione>
        <Sezione titolo={t.mobilita}>
          {p.mobilita.length
            ? <ul className="space-y-1.5">{p.mobilita.map((v) => <li key={v.testo}><Affermazione v={v} cita={cita} /></li>)}</ul>
            : <p>{p.nessuna_mobilita}</p>}
        </Sezione>
        {p.da_citare && (
          <Sezione titolo={t.citare}>
            <p><cite className="font-semibold">{p.da_citare.titolo}</cite>, {data(p.da_citare.data, t.lingua)} {cita(p.da_citare.prove)}</p>
            <p className="mt-1">{p.da_citare.testo}</p>
            <Copia riga={`“${p.da_citare.titolo}” (${p.da_citare.data.slice(0, 4)}), ${p.da_citare.url}`} t={t} />
          </Sezione>
        )}
        <ElencoProve prove={p.prove} t={t} />
      </div>
    </article>
  )
}

function Sezione({ titolo, children }: { titolo: string; children: ReactNode }) {
  return (
    <section className="sezione-scheda">
      <h3 className="font-semibold">{titolo}</h3>
      <div className="min-w-0">{children}</div>
    </section>
  )
}

const Affermazione = ({ v, cita }: { v: Voce; cita: Cita }) => <p>{v.testo} {cita(v.prove)}</p>

function Probabile({ p, t }: { p: Scheda; t: Testi }) {
  return (
    <div className="mt-5">
      <Avviso titolo={t.avviso_titolo} livello="h3">
        <p>{t.avviso_testo}</p>
        <p className="mt-2 font-semibold">{t.indizi}</p>
        <ul className="list-disc pl-5">{p.unione.indizi.map((i) => <li key={i}>{i}</li>)}</ul>
      </Avviso>
    </div>
  )
}

function Requisiti({ p, t, cita }: { p: Scheda; t: Testi; cita: Cita }) {
  return (
    <section className="border-t border-filo py-5">
      <h3 className="font-semibold">{t.esiti_titolo}</h3>
      <table className="tabella impilata mt-2">
        <thead>
          <tr>
            <th scope="col">{t.requisito}</th>
            <th scope="col" className="w-[24%]">{t.esito}</th>
            {FONTI.map((f) => <th key={f} scope="col" className="w-[14.5%]">{t.fonti[f]}</th>)}
            <th scope="col" className="w-[21%]">{t.scettico}</th>
          </tr>
        </thead>
        <tbody>
          {p.requisiti.map((r) => (
            <tr key={r.requisito_id}>
              <th scope="row" className="!font-normal">
                {r.testo}
                <span className="piccolo block text-tenue">{t[r.tipo]}</span>
              </th>
              <td data-nome={t.esito}>
                <span>
                  <Esito esito={r.esito} mancante={r.motivo_mancante} t={t} /> {cita(r.prove)}
                  {r.motivo && <span className="piccolo block text-tenue">{r.motivo}</span>}
                  {r.nota && <span className="piccolo mt-1 block font-semibold text-avviso">{r.nota}</span>}
                </span>
              </td>
              {FONTI.map((f) => <td key={f} data-nome={t.fonti[f]}><StatoDellaFonte stato={r.fonti[f] ?? 'non_cercato'} t={t} /></td>)}
              <td data-nome={t.scettico}>
                <span>
                  <Parere valore={r.scettico?.valore ?? null} t={t} />
                  {r.scettico && <span className="piccolo block text-tenue">{r.scettico.motivo}</span>}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-3"><span className="text-tenue">{t.ingresso}:</span> {p.ingresso}</p>
    </section>
  )
}

function UnDubbio({ d, t, cita }: { d: Dubbio; t: Testi; cita: Cita }) {
  const aperto = d.stato === 'aperta'
  return (
    <div className={`intero mb-4 border-l-4 pl-4 ${aperto ? 'border-avviso' : 'border-filo'}`}>
      <p className="font-semibold">
        {aperto ? <Segno forma="bandiera" tono="text-avviso">{t.aperto}</Segno> : <Segno forma="pieno">{t.risolto}</Segno>}
        <span className="font-normal text-tenue"> · {t.oggetti[d.oggetto] ?? t.dubbio}{d.requisito && `: ${d.requisito}`}</span>
      </p>
      <dl className="mt-1 grid gap-x-4 gap-y-1 sm:grid-cols-[7.5rem_minmax(0,1fr)]">
        <dt className="text-tenue">{t.dubbio}</dt>
        <dd>{d.motivo}</dd>
        <dt className="text-tenue">{t.risposta}</dt>
        <dd>
          {d.risposta
            ? <><strong className="font-semibold">{t.azioni[d.risposta.azione]}.</strong> {d.risposta.testo} {cita(d.risposta.prove)}</>
            : d.senza_risposta}
        </dd>
        <dt className="text-tenue">{t.come_finito}</dt>
        <dd>{[d.chiusura, aperto && t.resta_aperto, aperto && d.oggetto === 'esito' && t.piu_prudente].filter(Boolean).join(' ')}</dd>
      </dl>
    </div>
  )
}

function NuoveProve({ p, t }: { p: Scheda; t: Testi }) {
  if (!p.richieste.length) return null
  const nome = (id: string) => p.requisiti.find((r) => r.requisito_id === id)?.testo
  return (
    <div className="mt-3">
      <p className="text-tenue">{t.nuove_prove}</p>
      <ul className="mt-1 space-y-1">
        {p.richieste.map((q, n) => (
          <li key={n}>
            {nome(q.requisito_id)}: {q.cosa.replace(/\.$/, '')} ({t.fonti[q.fonte].toLowerCase()}).{' '}
            <StatoDellaFonte stato={q.stato} t={t} />
          </li>
        ))}
      </ul>
    </div>
  )
}

function Copia({ riga, t }: { riga: string; t: Testi }) {
  const [esito, setEsito] = useState<'' | 'si' | 'no'>('')
  const copia = async () => {
    try {
      await navigator.clipboard.writeText(riga)
      setEsito('si')
      setTimeout(() => setEsito(''), 2500)
    } catch {
      setEsito('no')
    }
  }
  return (
    <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 bg-foglio px-4 py-3">
      <p className="min-w-0 flex-1 basis-64 select-all [overflow-wrap:anywhere]">{riga}</p>
      <button type="button" className="non-stampare bottone bottone-basso" onClick={() => void copia()}>
        <span aria-live="polite">{esito === 'si' ? t.copiata : esito === 'no' ? t.copia_no : t.copia}</span>
      </button>
    </div>
  )
}

/** Tutte le prove della persona: chiuse a schermo, sempre stampate. */
function ElencoProve({ prove, t }: { prove: Prova[]; t: Testi }) {
  const [aperto, setAperto] = useState(false)
  const etichette = [...new Set(prove.map((p) => p.etichetta))]
  return (
    <Sezione titolo={t.prove}>
      <button type="button" className="non-stampare collegamento min-h-8" aria-expanded={aperto} onClick={() => setAperto(!aperto)}>
        {aperto ? t.nascondi_prove : t.mostra_prove(etichette.length)}
      </button>
      <ol className={`mt-2 space-y-4 ${aperto ? '' : 'solo-stampa'}`}>
        {etichette.map((e) => {
          const sue = prove.filter((p) => p.etichetta === e)
          const x = sue[0]!
          return (
            <li key={e} className="intero">
              <p>
                <strong className="text-accento">[{e}]</strong> {x.titolo}, {data(x.data_fonte, t.lingua)}.{' '}
                <span className="text-tenue">{t.letta} {data(x.data_lettura, t.lingua)}.</span>
              </p>
              {[...new Set(sue.map((p) => p.estratto))].map((testo) => (
                <blockquote key={testo} lang="" className="mt-1 border-l-2 border-filo pl-3 italic [overflow-wrap:anywhere]">“{testo}”</blockquote>
              ))}
              <p className="piccolo mt-1 [overflow-wrap:anywhere]">
                {apribile(x.url) ? <a className="collegamento" href={x.url} target="_blank" rel="noreferrer noopener">{x.url}</a> : x.url}
              </p>
            </li>
          )
        })}
      </ol>
    </Sezione>
  )
}
