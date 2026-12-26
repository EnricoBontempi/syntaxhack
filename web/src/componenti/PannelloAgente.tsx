import type { ReactNode } from 'react'

import { AGENTI, lavoro, STATI_AGENTE } from '../agenti'
import { racconta } from '../eventi'
import { dollari, durata, plurale } from '../formato'
import { T } from '../testi'
import type { Agente, Evento, Quadro, Ricerca } from '../tipi'
import { Dialogo } from './Dialogo'
import { mancato, segno, tempoMedio } from './Mappa'
import { Eventi, raccogli } from './Registro'
import { Scambi } from './Scambi'
import { Segno } from './Segni'

export function PannelloAgente({ scelto, chiudi, quadro, eventi, r, adesso }: {
  scelto: Agente | null; chiudi: () => void; quadro: Quadro; eventi: Evento[]; r: Ricerca; adesso: number
}) {
  const a = quadro.agenti.find((x) => x.id === scelto)
  return (
    <Dialogo aperto={!!a} chiudi={chiudi} etichetta="agente-titolo" className="pannello">
      {a && <Dentro id={a.id} chiudi={chiudi} quadro={quadro} eventi={eventi} r={r} adesso={adesso} />}
    </Dialogo>
  )
}

function Dentro({ id, chiudi, quadro, eventi, r, adesso }: {
  id: Agente; chiudi: () => void; quadro: Quadro; eventi: Evento[]; r: Ricerca; adesso: number
}) {
  const a = quadro.agenti.find((x) => x.id === id)!
  const [forma, tono] = segno(a, r)
  const suoi = quadro.messaggi.filter((m) => m.da === id || m.a === id)
  const righe = eventi.filter((e) => e.agente === id && e.tipo !== 'consulta').map((e) => racconta(e, r)).filter((x) => x !== null)
  const nome = (p: string | null) => r.persone.find((x) => x.id === p)?.nome
  return (
    <>
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="piccolo"><Segno forma={forma} tono={tono}>{mancato(a, r) || STATI_AGENTE[a.stato]}</Segno></p>
          <h2 id="agente-titolo" className="titolo-1 mt-1">{AGENTI[id].nome}</h2>
        </div>
        <button type="button" className="bottone bottone-basso" onClick={chiudi}>{T.chiudi}</button>
      </div>
      <p className="mt-3">{AGENTI[id].ruolo}</p>
      <dl className="mt-5 border-t border-filo">
        <Riga nome="Reads">{AGENTI[id].legge}</Riga>
        <Riga nome="Writes">{AGENTI[id].scrive}</Riga>
        <Riga nome="Done">{plurale(a.svolti, 'task', 'tasks')}{a.non_svolti > 0 && `, ${a.non_svolti} not completed`}{a.riprove > 0 && `, ${plurale(a.riprove, 'retry', 'retries')}`}</Riga>
        <Riga nome="Average time">{tempoMedio(a)}</Riga>
        <Riga nome="Spend">{r.finto ? 'None: demo' : a.speso_usd ? dollari(a.speso_usd) : 'None'}</Riga>
        {a.modello && <Riga nome="Model"><span className="dato">{a.modello}</span></Riga>}
      </dl>

      <Parte titolo="Working on">
        {a.attive.length
          ? (
            <ul className="space-y-1.5">
              {a.attive.map((x) => (
                <li key={x.giro + x.persona} className="flex flex-wrap items-baseline justify-between gap-x-4">
                  <span>{lavoro(id, x.giro)}{nome(x.persona) && <span className="text-tenue">, {nome(x.persona)}</span>}</span>
                  <span className="dato text-vivo">
                    {x.stato === 'in_coda' ? 'waiting' : x.stato === 'in_riprova' ? `retrying, ${durata(x.da, adesso)}` : durata(x.da, adesso)}
                  </span>
                </li>
              ))}
            </ul>
          )
          : <p className="text-tenue">Nothing right now.</p>}
      </Parte>
      <Parte titolo="Messages">
        <Scambi
          messaggi={[...suoi].reverse()} lingua={r.lingua}
          vuoto={['competenza', 'percorso', 'scettico', 'fonte_paper', 'fonte_tesi'].includes(id)
            ? 'No messages with other agents so far.' : 'This agent does not exchange messages: it hands its result to the next step.'}
        />
      </Parte>
      <Parte titolo="Activity">
        {righe.length ? <Eventi righe={raccogli(righe.reverse()).slice(0, 60)} senzaChi /> : <p className="text-tenue">Nothing recorded yet.</p>}
      </Parte>
    </>
  )
}

function Riga({ nome, children }: { nome: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[7.5rem_minmax(0,1fr)] gap-3 border-b border-filo py-2">
      <dt className="text-tenue">{nome}</dt><dd>{children}</dd>
    </div>
  )
}

function Parte({ titolo, children }: { titolo: string; children: ReactNode }) {
  return <section className="mt-7"><h3 className="titolo-3 mb-1.5">{titolo}</h3>{children}</section>
}
