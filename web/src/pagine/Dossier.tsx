import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { api } from '../api'
import { Confronto } from '../componenti/Confronto'
import { Naviga, type Tappa } from '../componenti/Naviga'
import { PannelloProva } from '../componenti/PannelloProva'
import { ApriProva, type Citazione } from '../componenti/Richiami'
import { SchedaPersona } from '../componenti/SchedaPersona'
import { Segno, StatoDellaFonte } from '../componenti/Segni'
import { Attesa, Avviso, MessaggioErrore } from '../componenti/Stati'
import { costoIgnoto, data, dollari } from '../formato'
import { useDati } from '../ganci'
import { eParziale, testiDi, type Testi } from '../testi'
import { FONTI, type Dossier, type Ricerca } from '../tipi'
import { Escluse } from './Escluse'

export function PaginaDossier({ ricerca }: { ricerca: Ricerca }) {
  const { dati: d, errore, ricarica } = useDati(() => api.dossier(ricerca.id), ricerca.id)
  const [citazione, setCitazione] = useState<Citazione | null>(null)
  const [vista] = useSearchParams()
  const t = testiDi(d?.lingua ?? ricerca.lingua)
  const fuori = vista.get('view') === 'left-out'

  // Un indirizzo con #persona funziona anche aprendo la pagina da zero.
  const pronto = d !== null && !fuori
  useEffect(() => {
    if (pronto && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView()
  }, [pronto])

  if (!d) return errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa testo="Opening the dossier…" />
  if (fuori) return <Escluse ricerca={ricerca} titolo={d.titolo} t={t} />
  return (
    <ApriProva value={setCitazione}>
      <Corpo d={d} r={ricerca} t={t} />
      <PannelloProva ricercaId={ricerca.id} citazione={citazione} chiudi={() => setCitazione(null)} t={t} />
    </ApriProva>
  )
}

function Corpo({ d, r, t }: { d: Dossier; r: Ricerca; t: Testi }) {
  const tappe = useMemo<Tappa[]>(() => [
    { id: 'apertura', nome: t.panoramica },
    ...(d.persone.length ? [{ id: 'confronto', nome: t.confronto }] : []),
    ...d.persone.map((p) => ({ id: p.id, nome: p.nome, posto: p.posto })),
  ], [d, t])
  return (
    <div lang={t.codice} className="colonna grid grid-cols-[minmax(0,1fr)] gap-x-14 lg:grid-cols-[12.5rem_minmax(0,1fr)]">
      <Naviga tappe={tappe} fuori={`/r/${r.id}?view=left-out`} t={t} />
      <div className="min-w-0 pt-8 lg:pt-14">
        <Apertura d={d} r={r} t={t} />
        {d.persone.length > 0 && <Confronto d={d} t={t} />}
        {d.persone.map((p) => <SchedaPersona key={p.id} p={p} t={t} />)}
      </div>
    </div>
  )
}

function Apertura({ d, r, t }: { d: Dossier; r: Ricerca; t: Testi }) {
  const quante = d.persone.length
  return (
    <section id="apertura" aria-labelledby="dossier-titolo" className="scroll-mt-20">
      <p className="text-tenue">{t.dossier} · {t.creato} {data(d.creato, t.codice)}</p>
      <h1 id="dossier-titolo" className="titolo-1 mt-2 max-w-[30ch]">{d.titolo}</h1>
      <div className="non-stampare mt-6 flex flex-wrap gap-3">
        <a className="bottone bottone-basso" href={api.markdown(r.id)} download>{t.scarica}</a>
        <button type="button" className="bottone bottone-basso" onClick={() => window.print()}>{t.stampa}</button>
      </div>
      {(r.fermata || eParziale(d)) && (
        <div className="mt-8"><Avviso titolo={t.parziale_titolo}><p>{t.parziale}</p></Avviso></div>
      )}
      {quante === 0 && <Vuoto d={d} r={r} t={t} />}
      <Numeri d={d} t={t} />
      <Requisiti d={d} t={t} />
      <div className="mt-12">
        <h2 className="titolo-2">{t.limiti}</h2>
        <ul className="mt-3 max-w-[48rem] list-disc space-y-1.5 pl-5 marker:text-tenue">
          {d.limiti.map((x) => <li key={x}>{x}</li>)}
        </ul>
        <Costo d={d} t={t} />
      </div>
    </section>
  )
}

function Numeri({ d, t }: { d: Dossier; t: Testi }) {
  const righe: [number, string][] = [
    [d.numeri.lavori_letti, t.numeri.lavori_letti],
    [d.numeri.persone_trovate, t.numeri.persone_trovate],
    [d.numeri.in_lista, t.numeri.in_lista],
    [d.numeri.esaminate, t.numeri.esaminate],
    [d.persone.length, t.numeri.nel_dossier],
  ]
  return (
    <dl className="mt-10 grid grid-cols-2 gap-x-6 gap-y-3 border-y border-filo py-4 sm:grid-cols-5">
      {righe.map(([n, nome]) => (
        <div key={nome} className="flex flex-col-reverse justify-end last:text-accento">
          <dt className="piccolo">{nome}</dt>
          <dd className="text-[1.6rem] leading-tight">{n}</dd>
        </div>
      ))}
    </dl>
  )
}

function Requisiti({ d, t }: { d: Dossier; t: Testi }) {
  const { fonti } = d
  return (
    <div className="mt-12">
      <h2 className="titolo-2">{t.requisiti}</h2>
      <p className="mt-1.5 max-w-[46rem] text-tenue">
        {t.giudizi[fonti.giudizio]} {t.archivi}:{' '}
        {FONTI.map((f) => `${t.fonti[f].toLowerCase()}, ${fonti.archivi[f].join(', ')}`).join('; ')}.
      </p>
      {fonti.guasti.map((g) => (
        <p key={g} className="mt-1"><Segno forma="errore" tono="text-errore">{g} {t.guasti}</Segno></p>
      ))}
      <table className="tabella impilata mt-4">
        <thead>
          <tr>
            <th scope="col">{t.requisito}</th>
            {FONTI.map((f) => <th key={f} scope="col" className="w-[12rem]">{t.fonti[f]}</th>)}
          </tr>
        </thead>
        <tbody>
          {d.requisiti.map((q) => (
            <tr key={q.id}>
              <th scope="row" className="!font-normal">
                {q.testo}
                <span className="piccolo block text-tenue">
                  {t[q.tipo]}{!q.verificabile && `. ${t.non_verificabile}: ${q.perche_no}`}
                </span>
              </th>
              {FONTI.map((f) => {
                const x = fonti.stati[q.id]?.[f]
                return (
                  <td key={f} data-nome={t.fonti[f]}>
                    <span>
                      <StatoDellaFonte stato={x?.stato ?? 'non_cercato'} t={t} />
                      {!!x?.lavori && (
                        <span className="piccolo block text-tenue">
                          {t.lavori(x.lavori)}{x.stato === 'non_trovato' && `, ${t.senza_prove}`}
                        </span>
                      )}
                    </span>
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Vuoto({ d, r, t }: { d: Dossier; r: Ricerca; t: Testi }) {
  return (
    <div className="mt-8 border-l-4 border-bordo bg-foglio px-5 py-4">
      <h2 className="titolo-3">{t.vuoto_titolo}</h2>
      <p className="mt-1.5 max-w-[44rem]">{t.vuoto}</p>
      {d.escluse_dopo_esame.length > 0 && (
        <>
          <p className="mt-3 font-semibold">{t.motivi}</p>
          <ul className="list-disc pl-5">
            {d.escluse_dopo_esame.map((x) => <li key={x.motivo}>{x.motivo} ({x.persone})</li>)}
          </ul>
        </>
      )}
      <Link className="non-stampare collegamento mt-3 inline-block" to={`/r/${r.id}?view=left-out`}>{t.guarda_fuori}</Link>
    </div>
  )
}

function Costo({ d, t }: { d: Dossier; t: Testi }) {
  const ignoto = costoIgnoto(d.spesa)
  return (
    <p className="piccolo mt-4 text-tenue">
      {t.spesa}: {dollari(d.spesa.speso_usd)}{d.spesa.stimato && ` (${t.stimata})`}
      {ignoto && `, ${t.ignota(ignoto)}`}.
    </p>
  )
}
