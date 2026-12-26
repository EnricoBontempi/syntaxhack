import { nomeAgente } from '../agenti'
import { ora } from '../formato'
import { motivoTurno, T } from '../testi'
import type { Agente, Messaggio, StatoFonte } from '../tipi'
import { Icona, Segno, StatoDellaFonte } from './Segni'

/** Le parole che gli agenti si sono scritti. Se non ce ne sono, lo si dice. */
export function Scambi({ messaggi, lingua, vuoto, conNome = true }: {
  messaggi: Messaggio[]; lingua: string | null; vuoto: string; conNome?: boolean
}) {
  if (!messaggi.length) return <p className="py-6 text-tenue">{vuoto}</p>
  return (
    <ol className="divide-y divide-filo">
      {messaggi.map((m) => <li key={m.id} className="py-4"><Uno m={m} lingua={lingua} conNome={conNome} /></li>)}
    </ol>
  )
}

function Uno({ m, lingua, conNome }: { m: Messaggio; lingua: string | null; conNome: boolean }) {
  return (
    <>
      <p className="piccolo flex flex-wrap items-baseline gap-x-2 text-tenue">
        {conNome && <span className="font-semibold text-testo">{m.nome}</span>}
        <span>{m.tipo === 'richiesta' ? 'Evidence request' : m.oggetto === 'identita' ? 'Identity' : T.oggetti[m.oggetto] ?? T.dubbio}{m.requisito && <>: <span lang={lingua ?? undefined}>{m.requisito}</span></>}</span>
      </p>
      <Battuta da={m.da} a={m.a} quando={m.quando}>
        <p lang={lingua ?? undefined}>{m.testo}</p>
        {m.esito_proposto && <p className="piccolo mt-1 text-tenue">Proposed outcome: {T.esiti[m.esito_proposto].toLowerCase()}</p>}
      </Battuta>
      {m.tipo === 'richiesta' && (
        <p className="piccolo mt-2 pl-4">
          {m.stato === 'in_corso' ? <Segno forma="attesa" tono="text-vivo">Searching</Segno> : <StatoDellaFonte stato={m.stato as StatoFonte} />}
          {!!m.prove && <span className="text-tenue"> · {m.prove === 1 ? '1 new extract' : `${m.prove} new extracts`}</span>}
        </p>
      )}
      {m.tipo === 'obiezione' && (m.risposta
        ? (
          <Battuta da={m.a} a={m.da} quando={m.risposta.quando}>
            <p lang={lingua ?? undefined}><strong lang="en">{T.azioni[m.risposta.azione]}.</strong> {m.risposta.testo}</p>
          </Battuta>
        )
        : <p className="piccolo mt-2 pl-4 text-tenue">{m.motivo ? `No answer: ${motivoTurno(m.motivo)}.` : 'No answer yet.'}</p>)}
      {m.tipo === 'obiezione' && m.risposta && (
        <p className="piccolo mt-2 pl-4">
          {m.stato === 'aperta' ? <Segno forma="bandiera" tono="text-avviso">Still open</Segno> : <Segno forma="pieno" tono="text-fonte">Settled</Segno>}
          {m.chiusura && <span className="text-tenue" lang={lingua ?? undefined}> · {m.chiusura}</span>}
        </p>
      )}
    </>
  )
}

function Battuta({ da, a, quando, children }: { da: Agente; a: Agente; quando: string | null; children: React.ReactNode }) {
  return (
    <div className={`mt-2 border-l-2 pl-4 ${da === 'scettico' ? 'border-avviso' : 'border-vivo'}`}>
      <p className="piccolo flex items-center gap-1.5 text-tenue">
        <span className="font-semibold text-testo">{nomeAgente(da)}</span>
        <Icona forma="freccia" className="!size-3" /><span className="sr-only">to</span> {nomeAgente(a)}
        {quando && <time className="dato ml-auto" dateTime={quando}>{ora(quando)}</time>}
      </p>
      <div className="mt-0.5">{children}</div>
    </div>
  )
}
