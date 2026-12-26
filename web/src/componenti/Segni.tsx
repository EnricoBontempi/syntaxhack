import type { ReactNode } from 'react'

import type { Testi } from '../testi'
import type { StatoFonte, ValoreEsito, ValoreParere } from '../tipi'

type Forma = 'pieno' | 'mezzo' | 'vuoto' | 'errore' | 'punti' | 'bandiera' | 'domanda' | 'attesa'

/** Ogni segno ha una forma diversa: si distingue anche senza colore. */
const FORME: Record<Forma, ReactNode> = {
  pieno: (
    <>
      <circle cx="8" cy="8" r="7" fill="currentColor" />
      <path d="m4.8 8.3 2.2 2.2 4.2-4.7" stroke="var(--carta)" strokeWidth="1.7" fill="none" />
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
  attesa: <circle cx="8" cy="8" r="3" fill="currentColor" className="battito" />,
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
  dimostrato: ['pieno', 'text-accento font-semibold'],
  parziale: ['mezzo', 'font-semibold'],
  non_trovato: ['vuoto', 'text-tenue'],
}

/** Dimostrato, parziale o non trovato. Se l'esito manca si dice perché (R8). */
export function Esito({ esito, mancante, t }: { esito: ValoreEsito | null; mancante: string; t: Testi }) {
  if (!esito) return <StatoDellaFonte stato={mancante === 'errore' ? 'errore' : 'non_cercato'} t={t} />
  const [forma, tono] = ESITI[esito]
  return <Segno forma={forma} tono={tono}>{t.esiti[esito]}</Segno>
}

const STATI: Record<StatoFonte, [Forma, string]> = {
  trovato: ['pieno', ''],
  non_trovato: ['vuoto', 'text-tenue'],
  errore: ['errore', 'text-errore'],
  non_cercato: ['punti', 'text-tenue'],
}

export function StatoDellaFonte({ stato, t }: { stato: StatoFonte; t: Testi }) {
  const [forma, tono] = STATI[stato]
  return <Segno forma={forma} tono={tono}>{t.stati[stato]}</Segno>
}

const PARERI: Record<ValoreParere, [Forma, string]> = {
  confermo: ['pieno', ''],
  contesto: ['bandiera', 'text-avviso font-semibold'],
  non_posso_stabilirlo: ['domanda', 'text-tenue'],
}

export function Parere({ valore, t }: { valore: ValoreParere | null; t: Testi }) {
  if (!valore) return <span className="text-tenue">{t.non_richiesto}</span>
  const [forma, tono] = PARERI[valore]
  return <Segno forma={forma} tono={tono}>{t.pareri[valore]}</Segno>
}
