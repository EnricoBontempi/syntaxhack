import type { ReactNode } from 'react'

import { T } from '../testi'
import type { StatoFonte, ValoreEsito, ValoreParere } from '../tipi'

export type Forma = 'pieno' | 'mezzo' | 'vuoto' | 'errore' | 'punti' | 'bandiera' | 'domanda' | 'attesa' | 'fermo' | 'freccia'

/** Ogni segno ha una forma diversa: si distingue anche senza colore. */
const FORME: Record<Forma, ReactNode> = {
  pieno: (
    <>
      <circle cx="8" cy="8" r="7" fill="currentColor" />
      <path d="m4.8 8.3 2.2 2.2 4.2-4.7" stroke="var(--fondo)" strokeWidth="1.7" fill="none" />
    </>
  ),
  mezzo: (
    <>
      <circle cx="8" cy="8" r="6.2" stroke="currentColor" strokeWidth="1.6" fill="none" />
      <path d="M8 1.8a6.2 6.2 0 0 0 0 12.4z" fill="currentColor" />
    </>
  ),
  vuoto: (
    <>
      <circle cx="8" cy="8" r="6.2" stroke="currentColor" strokeWidth="1.4" fill="none" />
      <path d="M5.2 8h5.6" stroke="currentColor" strokeWidth="1.4" />
    </>
  ),
  errore: (
    <>
      <path d="M8 1.8 15 14H1z" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinejoin="round" />
      <path d="M8 6v3.8M8 11.2v1.3" stroke="currentColor" strokeWidth="1.5" />
    </>
  ),
  punti: <circle cx="8" cy="8" r="6.2" stroke="currentColor" strokeWidth="1.5" strokeDasharray="1.6 2.3" fill="none" />,
  bandiera: <path d="M3.5 15V2h9l-2.2 3.5L12.5 9h-9" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinejoin="round" />,
  domanda: (
    <>
      <circle cx="8" cy="8" r="6.2" stroke="currentColor" strokeWidth="1.4" fill="none" />
      <path d="M6.2 6.4c.2-2 3.7-1.9 3.6.1-.1 1.2-1.8 1.3-1.8 2.7M8 10.6v1.2" stroke="currentColor" strokeWidth="1.4" fill="none" />
    </>
  ),
  attesa: (
    <>
      <circle cx="8" cy="8" r="6.2" stroke="currentColor" strokeWidth="1.4" fill="none" opacity="0.45" />
      <circle cx="8" cy="8" r="3" fill="currentColor" />
    </>
  ),
  freccia: <path d="M2 8h11M9 3.8 13.2 8 9 12.2" stroke="currentColor" strokeWidth="1.7" fill="none" />,
  fermo: <rect x="2.6" y="2.6" width="10.8" height="10.8" rx="1.6" stroke="currentColor" strokeWidth="1.6" fill="none" />,
}

export function Icona({ forma, className = '' }: { forma: Forma; className?: string }) {
  return (
    <svg viewBox="0 0 16 16" className={`size-[1.05em] shrink-0 ${className}`} aria-hidden="true">
      {FORME[forma]}
    </svg>
  )
}

export function Segno({ forma, tono = '', children }: { forma: Forma; tono?: string; children: ReactNode }) {
  return (
    <span className="inline-flex items-baseline gap-1.5">
      <Icona forma={forma} className={`translate-y-[0.16em] ${tono}`} />
      <span className={tono}>{children}</span>
    </span>
  )
}

const ESITI: Record<ValoreEsito, [Forma, string]> = {
  dimostrato: ['pieno', 'text-fonte font-semibold'],
  parziale: ['mezzo', 'text-avviso font-semibold'],
  non_trovato: ['vuoto', 'text-tenue'],
}

/** Dimostrato, parziale o non trovato. Se l'esito manca si dice perché (R8). */
export function Esito({ esito, mancante }: { esito: ValoreEsito | null; mancante: string }) {
  if (!esito) return <StatoDellaFonte stato={mancante === 'errore' ? 'errore' : 'non_cercato'} />
  const [forma, tono] = ESITI[esito]
  return <Segno forma={forma} tono={tono}>{T.esiti[esito]}</Segno>
}

const STATI: Record<StatoFonte, [Forma, string]> = {
  trovato: ['pieno', 'text-fonte'],
  non_trovato: ['vuoto', 'text-tenue'],
  errore: ['errore', 'text-errore'],
  non_cercato: ['punti', 'text-tenue'],
}

export function StatoDellaFonte({ stato }: { stato: StatoFonte }) {
  const [forma, tono] = STATI[stato]
  return <Segno forma={forma} tono={tono}>{T.stati[stato]}</Segno>
}

const PARERI: Record<ValoreParere, [Forma, string]> = {
  confermo: ['pieno', ''],
  contesto: ['bandiera', 'text-avviso font-semibold'],
  non_posso_stabilirlo: ['domanda', 'text-tenue'],
}

export function Parere({ valore }: { valore: ValoreParere | null }) {
  if (!valore) return <span className="text-tenue">{T.non_richiesto}</span>
  const [forma, tono] = PARERI[valore]
  return <Segno forma={forma} tono={tono}>{T.pareri[valore]}</Segno>
}
