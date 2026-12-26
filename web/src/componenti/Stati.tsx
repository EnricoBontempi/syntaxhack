import type { ReactNode } from 'react'

import { Icona } from './Segni'

export function Attesa({ testo = 'Loading…' }: { testo?: string }) {
  return (
    <p className="colonna flex items-center gap-2.5 py-20 text-tenue" role="status">
      <Icona forma="attesa" className="text-vivo" /> {testo}
    </p>
  )
}

export function MessaggioErrore({ testo, riprova }: { testo: string; riprova?: () => void }) {
  return (
    <div className="colonna py-20" role="alert">
      <p className="flex max-w-[38rem] items-baseline gap-2.5">
        <Icona forma="errore" className="translate-y-0.5 text-errore" /> {testo}
      </p>
      {riprova && <button type="button" className="bottone mt-6" onClick={riprova}>Try again</button>}
    </div>
  )
}

export function Avviso({ titolo, children, livello: Titolo = 'h2' }: {
  titolo: string
  children: ReactNode
  livello?: 'h2' | 'h3' | 'h4'
}) {
  return (
    <div className="intero rounded-lg border border-avviso/55 bg-avviso/8 px-5 py-4">
      <Titolo className="titolo-3 flex items-baseline gap-2 text-avviso">
        <Icona forma="errore" className="translate-y-0.5" /> {titolo}
      </Titolo>
      <div className="mt-1.5">{children}</div>
    </div>
  )
}

export function ErroreCampo({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p id={id} className="piccolo mt-1.5 flex items-baseline gap-1.5 font-semibold text-errore">
      <Icona forma="errore" className="translate-y-0.5" /> <span>{children}</span>
    </p>
  )
}
