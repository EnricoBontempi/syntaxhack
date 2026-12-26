import { useMemo, useState } from 'react'

import { racconta, type Riga } from '../eventi'
import { ora, plurale } from '../formato'
import type { Evento, Ricerca } from '../tipi'

type Vista = 'chiave' | 'tutto' | 'problema'
const PAGINA = 80

/** Il registro degli eventi, dal più recente. Di base solo quelli che contano. */
export function Registro({ eventi, r, altri, caricaPrima }: {
  eventi: Evento[]; r: Ricerca; altri: boolean; caricaPrima: () => Promise<void>
}) {
  const [vista, setVista] = useState<Vista>('chiave')
  const [quanti, setQuanti] = useState(PAGINA)
  const righe = useMemo(() => eventi.map((e) => racconta(e, r)).filter((x) => x !== null).reverse(), [eventi, r])
  const problemi = righe.filter((x) => x.peso === 'problema').length
  const scelte = raccogli(righe.filter((x) => vista === 'tutto' || x.peso === 'problema' || (vista === 'chiave' && x.peso === 'chiave')))
  const nomi: [Vista, string][] = [['chiave', 'Highlights'], ['tutto', 'Everything'], ['problema', `Problems (${problemi})`]]
  return (
    <div>
      <div className="segmenti" role="group" aria-label="Events to show">
        {nomi.map(([id, nome]) => (
          <button key={id} type="button" aria-pressed={vista === id} onClick={() => { setVista(id); setQuanti(PAGINA) }}>{nome}</button>
        ))}
      </div>
      {scelte.length
        ? <div className="mt-3"><Eventi righe={scelte.slice(0, quanti)} /></div>
        : <p className="py-6 text-tenue">{vista === 'problema' ? 'No errors, retries or skipped steps.' : 'Nothing has happened yet.'}</p>}
      {(scelte.length > quanti || altri) && (
        <button
          type="button" className="bottone bottone-basso mt-4"
          onClick={() => { setQuanti(quanti + PAGINA); if (scelte.length <= quanti + PAGINA && altri) void caricaPrima() }}
        >
          Show earlier events
        </button>
      )}
      <p className="sr-only" role="status">{plurale(scelte.length, 'event', 'events')}</p>
    </div>
  )
}

/** Righe uguali di seguito diventano una sola, con quante volte è successo. */
export function raccogli(righe: Riga[]): Riga[] {
  const gruppi: { riga: Riga; volte: number }[] = []
  for (const riga of righe) {
    const u = gruppi.at(-1)
    if (u && u.riga.chi === riga.chi && u.riga.testo === riga.testo) u.volte++
    else gruppi.push({ riga, volte: 1 })
  }
  return gruppi.map(({ riga, volte }) => (volte > 1 ? { ...riga, testo: `${riga.testo}, ${volte} times` } : riga))
}

export function Eventi({ righe, senzaChi = false }: { righe: Riga[]; senzaChi?: boolean }) {
  // Solo ciò che arriva dopo l'apertura si fa notare.
  const [apertura] = useState(() => righe[0]?.id ?? 0)
  return (
    <ol className="divide-y divide-filo/70">
      {righe.map((x) => (
        <li key={x.id} className={`grid grid-cols-[4.6rem_minmax(0,1fr)] gap-x-3 py-1.5 ${senzaChi ? '' : 'sm:grid-cols-[4.6rem_6.5rem_minmax(0,1fr)]'} ${x.id > apertura ? 'arriva' : ''}`}>
          <time className="dato pt-0.5 text-tenue" dateTime={x.quando}>{ora(x.quando)}</time>
          {!senzaChi && <span className="piccolo pt-px font-semibold">{x.chi}</span>}
          <span className={`piccolo pt-px ${senzaChi ? '' : 'col-start-2 sm:col-start-3'} ${x.peso === 'problema' ? 'text-avviso' : x.peso === 'dettaglio' ? 'text-tenue' : ''}`}>{x.testo}</span>
        </li>
      ))}
    </ol>
  )
}
