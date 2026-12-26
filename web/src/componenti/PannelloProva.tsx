import { useEffect, useState } from 'react'

import { api } from '../api'
import { data } from '../formato'
import { T } from '../testi'
import type { Prova, StatoLink } from '../tipi'
import { Dialogo } from './Dialogo'
import type { Citazione } from './Richiami'
import { Segno } from './Segni'

export function PannelloProva({ ricercaId, finto, citazione, chiudi }: {
  ricercaId: string; finto: boolean; citazione: Citazione | null; chiudi: () => void
}) {
  return (
    <Dialogo aperto={citazione !== null} chiudi={chiudi} etichetta="prova-titolo" className="pannello">
      {citazione && finto && <p className="piccolo mb-4 text-avviso">Demo: this source is invented, its address leads nowhere.</p>}
      {citazione && <Contenuto key={citazione.prove[0]!.id} ricercaId={ricercaId} citazione={citazione} chiudi={chiudi} />}
    </Dialogo>
  )
}

function Contenuto({ ricercaId, citazione, chiudi }: {
  ricercaId: string; citazione: Citazione; chiudi: () => void
}) {
  const prima = citazione.prove[0]!
  const mostrati = new Set(citazione.prove.map((p) => p.estratto))
  const altre = citazione.tutte.filter((p) => !mostrati.has(p.estratto))
  return (
    <>
      <div className="flex items-start justify-between gap-4">
        <p className="piccolo pt-2 text-tenue">
          <strong className="mr-1.5 text-base text-fonte">[{prima.etichetta}]</strong>
          {T.fonte[prima.tipo]}{prima.in_corso && `, ${T.in_corso}`} · {citazione.persona}
        </p>
        <button type="button" className="bottone bottone-basso" onClick={chiudi}>{T.chiudi}</button>
      </div>
      <h2 id="prova-titolo" className="titolo-2 mt-4 [overflow-wrap:anywhere]">{prima.titolo}</h2>

      <h3 className="piccolo mt-7 text-tenue">{T.estratto}</h3>
      <Estratti prove={citazione.prove} grande />

      <dl className="mt-7 border-t border-filo">
        <Riga nome={T.data_fonte}>{data(prima.data_fonte)}</Riga>
        <Riga nome={T.letta}>{data(prima.data_lettura)}</Riga>
        <Riga nome={T.posizione}>
          {prima.tipo === 'tesi' ? T.autore_tesi : T.posizioni[prima.posizione]}
        </Riga>
      </dl>
      <Collegamento ricercaId={ricercaId} prova={prima} />

      {altre.length > 0 && (
        <section className="mt-9">
          <h3 className="titolo-3">{T.altri_estratti}</h3>
          <Estratti prove={altre} />
        </section>
      )}
    </>
  )
}

function Estratti({ prove, grande = false }: { prove: Prova[]; grande?: boolean }) {
  const unici = [...new Map(prove.map((p) => [p.estratto, p])).values()]
  return unici.map((p) => (
    <figure key={p.id} className="mt-3">
      <blockquote
        lang="" className={`estratto ${grande ? 'text-[1.15rem] leading-snug' : ''}`}
      >
        “{p.estratto}”
      </blockquote>
      <figcaption className="piccolo mt-1.5 pl-4 text-tenue">{T.da_dove}: {T.campi[p.campo].toLowerCase()}</figcaption>
    </figure>
  ))
}

function Riga({ nome, children }: { nome: string; children: string }) {
  return (
    <div className="grid grid-cols-[9.5rem_minmax(0,1fr)] gap-3 border-b border-filo py-2">
      <dt className="text-tenue">{nome}</dt>
      <dd>{children}</dd>
    </div>
  )
}

export const apribile = (url: string) => /^https?:\/\//i.test(url)

/** Il link si controlla quando il pannello si apre: se non funziona, lo si dice. */
function Collegamento({ ricercaId, prova }: { ricercaId: string; prova: Prova }) {
  const [stato, setStato] = useState<StatoLink | null>(null)
  useEffect(() => {
    let vivo = true
    api.link(ricercaId, prova.id).then(
      (r) => { if (vivo) setStato(r.stato) },
      () => { if (vivo) setStato('da_verificare') },
    )
    return () => { vivo = false }
  }, [ricercaId, prova.id])
  return (
    <div className="mt-5">
      {apribile(prova.url)
        ? (
          <a className="collegamento font-semibold" href={prova.url} target="_blank" rel="noreferrer noopener">
            {T.apri_fonte} <span aria-hidden="true">↗</span>
          </a>
        ) : null}
      <p className="piccolo mt-1 text-tenue [overflow-wrap:anywhere]">{prova.url}</p>
      <p className="piccolo mt-2.5" role="status">
        {stato === null ? <Segno forma="attesa" tono="text-tenue">{T.link.controllo}</Segno>
          : stato === 'attivo' ? <Segno forma="pieno">{T.link.attivo}</Segno>
            : stato === 'non_attivo' ? <Segno forma="errore" tono="font-semibold text-errore">{T.link.non_attivo}</Segno>
              : <Segno forma="domanda" tono="text-tenue">{T.link.da_verificare}</Segno>}
      </p>
    </div>
  )
}
