import type { ReactNode } from 'react'
import { Link } from 'react-router'

import { AGENTI } from '../agenti'
import { api } from '../api'
import { Segno } from '../componenti/Segni'
import { Attesa, MessaggioErrore } from '../componenti/Stati'
import { dollari } from '../formato'
import { useDati, useTitolo } from '../ganci'
import type { Agente, Sistema as Dati } from '../tipi'

const SERVE: Record<string, ReactNode> = {
  ANTHROPIC_API_KEY: <><code className="dato">ANTHROPIC_API_KEY</code>: a Claude API key, for the models.</>,
  LLM_MODO: <><code className="dato">LLM_MODO=vivo</code>: turns on the real models.</>,
  FONTI_MODO: <><code className="dato">FONTI_MODO=vivo</code>: turns on OpenAlex, HAL, theses.fr and arXiv.</>,
}

/** Ciò che manca per una ricerca vera, con i nomi esatti delle impostazioni. */
export function Mancanze({ s }: { s: Dati }) {
  if (!s.mancano.length) return null
  return (
    <>
      <p>Whoever runs this server needs to set, then restart it:</p>
      <ul className="mt-1.5 list-disc space-y-1 pl-5 marker:text-tenue">
        {s.mancano.map((x) => <li key={x}>{SERVE[x]}</li>)}
        {!s.chiavi.openalex && <li><code className="dato">OPENALEX_API_KEY</code>: recommended, for higher OpenAlex limits.</li>}
      </ul>
    </>
  )
}

export function Sistema() {
  const { dati: s, errore, ricarica } = useDati(api.sistema, 'sistema')
  useTitolo('How it works')
  if (!s) return errore && errore.stato !== 401 ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa />
  return (
    <div className="colonna py-8 md:py-12">
      <h1 className="titolo-1">How it works</h1>
      <section aria-labelledby="stato" className="piano mt-8 grid gap-x-12 gap-y-6 px-5 py-6 sm:px-7 lg:grid-cols-2">
        <div>
          <h2 id="stato" className="titolo-2">This server</h2>
          <p className="mt-2">
            {s.reale
              ? <Segno forma="pieno" tono="text-fonte">Real searches are available</Segno>
              : <Segno forma="punti" tono="text-avviso">Only demo searches are available</Segno>}
          </p>
          <div className="mt-3 text-tenue"><Mancanze s={s} /></div>
        </div>
        <dl className="grid content-start gap-x-6 gap-y-3 sm:grid-cols-2">
          <Voce nome="Models">{{ vivo: 'Claude API', coda: 'External agents, through a file queue', finto: 'Scripted, demo only' }[s.modelli]}</Voce>
          <Voce nome="Archives">{{ vivo: 'Live', registra: 'Live, and recorded', ripeti: 'Recorded answers', finto: 'Invented, demo only' }[s.fonti]}</Voce>
          <Voce nome="Cap per search">Quick {dollari(s.ambiti.demo.usd)}, full {dollari(s.ambiti.completa.usd)}</Voce>
          <Voce nome="Left to spend today">{s.giorno ? `${dollari(s.giorno.resto_usd)} of ${dollari(s.giorno.tetto_usd)}` : 'Not applicable: demo searches are free'}</Voce>
        </dl>
      </section>

      <section aria-labelledby="agenti" className="mt-12">
        <h2 id="agenti" className="titolo-2">Nine agents, one job each</h2>
        <p className="mt-1.5 max-w-[46rem] text-tenue">
          Names never reach a model. Outcomes, thresholds and order are decided by fixed rules, not by a model.
        </p>
        <table className="tabella impilata mt-4">
          <thead><tr><th scope="col" className="w-[10rem]">Agent</th><th scope="col">What it does</th><th scope="col">Reads</th><th scope="col">Writes</th></tr></thead>
          <tbody>
            {(Object.keys(AGENTI) as Agente[]).map((id) => (
              <tr key={id}>
                <th scope="row">{AGENTI[id].nome}</th>
                <td>{AGENTI[id].ruolo}</td>
                <td data-nome="Reads" className="text-tenue">{AGENTI[id].legge}</td>
                <td data-nome="Writes" className="text-tenue">{AGENTI[id].scrive}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section aria-labelledby="regole" className="mt-12 max-w-[46rem]">
        <h2 id="regole" className="titolo-2">What it never does</h2>
        <ul className="mt-3 list-disc space-y-1.5 pl-5 marker:text-tenue">
          <li>It gives nobody a score. People are ordered by how many requirements are demonstrated.</li>
          <li>It never contacts or rejects anyone. Decisions are yours, and stay in your notes.</li>
          <li>It does not use age, health, origin, family or opinions.</li>
          <li>It does not find people who have not published papers or theses.</li>
        </ul>
        <Link to="/rimozione" className="collegamento mt-4 inline-block">What we keep and how to be removed</Link>
      </section>
    </div>
  )
}

function Voce({ nome, children }: { nome: string; children: ReactNode }) {
  return <div><dt className="piccolo text-tenue">{nome}</dt><dd>{children}</dd></div>
}
