import { useEffect, useState } from 'react'

import { api } from '../api'
import { data } from '../formato'
import type { Testi } from '../testi'
import type { Prova, StatoLink } from '../tipi'
import { Dialogo } from './Dialogo'
import type { Citazione } from './Richiami'
import { Segno } from './Segni'

export function PannelloProva({ ricercaId, citazione, chiudi, t }: {
  ricercaId: string; citazione: Citazione | null; chiudi: () => void; t: Testi
}) {
  return (
    <Dialogo aperto={citazione !== null} chiudi={chiudi} etichetta="prova-titolo" className="pannello" lang={t.codice}>
      {citazione && <Contenuto key={citazione.prove[0]!.id} ricercaId={ricercaId} citazione={citazione} chiudi={chiudi} t={t} />}
    </Dialogo>
  )
}

function Contenuto({ ricercaId, citazione, chiudi, t }: {
  ricercaId: string; citazione: Citazione; chiudi: () => void; t: Testi
}) {
  const prima = citazione.prove[0]!
  const mostrati = new Set(citazione.prove.map((p) => p.estratto))
  const altre = citazione.tutte.filter((p) => !mostrati.has(p.estratto))
  return (
    <>
      <div className="flex items-start justify-between gap-4">
        <p className="piccolo pt-2 text-tenue">
          <strong className="mr-1.5 text-base text-accento">[{prima.etichetta}]</strong>
          {t.fonte[prima.tipo]}{prima.in_corso && `, ${t.in_corso}`} · {citazione.persona}
        </p>
        <button type="button" className="bottone bottone-basso" onClick={chiudi}>{t.chiudi}</button>
      </div>
      <h2 id="prova-titolo" className="titolo-2 mt-4 [overflow-wrap:anywhere]">{prima.titolo}</h2>

      <h3 className="piccolo mt-7 text-tenue">{t.estratto}</h3>
      <Estratti prove={citazione.prove} t={t} grande />

      <dl className="mt-7 border-t border-filo">
        <Riga nome={t.data_fonte}>{data(prima.data_fonte, t.codice)}</Riga>
        <Riga nome={t.letta}>{data(prima.data_lettura, t.codice)}</Riga>
        <Riga nome={t.posizione}>
          {prima.tipo === 'tesi' ? t.autore_tesi : t.posizioni[prima.posizione]}
        </Riga>
      </dl>
      <Collegamento ricercaId={ricercaId} prova={prima} t={t} />

      {altre.length > 0 && (
        <section className="mt-9">
          <h3 className="titolo-3">{t.altri_estratti}</h3>
          <Estratti prove={altre} t={t} />
        </section>
      )}
    </>
  )
}

function Estratti({ prove, t, grande = false }: { prove: Prova[]; t: Testi; grande?: boolean }) {
  const unici = [...new Map(prove.map((p) => [p.estratto, p])).values()]
  return unici.map((p) => (
    <figure key={p.id} className="mt-3">
      <blockquote
        lang="" className={`border-l-2 border-accento pl-4 italic [overflow-wrap:anywhere] ${grande ? 'text-[1.2rem] leading-snug' : ''}`}
      >
        “{p.estratto}”
      </blockquote>
      <figcaption className="piccolo mt-1.5 pl-4 text-tenue">{t.da_dove}: {t.campi[p.campo].toLowerCase()}</figcaption>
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
function Collegamento({ ricercaId, prova, t }: { ricercaId: string; prova: Prova; t: Testi }) {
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
            {t.apri_fonte} <span aria-hidden="true">↗</span>
          </a>
        ) : null}
      <p className="piccolo mt-1 text-tenue [overflow-wrap:anywhere]">{prova.url}</p>
      <p className="piccolo mt-2.5" role="status">
        {stato === null ? <Segno forma="attesa" tono="text-tenue">{t.link.controllo}</Segno>
          : stato === 'attivo' ? <Segno forma="pieno">{t.link.attivo}</Segno>
            : stato === 'non_attivo' ? <Segno forma="errore" tono="font-semibold text-errore">{t.link.non_attivo}</Segno>
              : <Segno forma="domanda" tono="text-tenue">{t.link.da_verificare}</Segno>}
      </p>
    </div>
  )
}
