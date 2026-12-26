import { ESITI_RICERCA, STATI_APERTI } from '../testi'
import type { EsitoRicerca, StatoRicerca } from '../tipi'
import { Icona, type Forma } from './Segni'

const FORME: Record<EsitoRicerca, [Forma, string]> = {
  completa: ['pieno', 'text-fonte'], parziale: ['mezzo', 'text-avviso'], fallita: ['errore', 'text-errore'],
  annullata: ['fermo', 'text-tenue'], non_avviata: ['vuoto', 'text-tenue'], senza_fonti: ['errore', 'text-errore'],
}

/** Lo stato di una ricerca: forma, colore e parola insieme. */
export function StatoDellaRicerca({ stato, esito }: { stato: StatoRicerca; esito: EsitoRicerca | null }) {
  const [forma, tono]: [Forma, string] = esito ? FORME[esito]
    : stato === 'da_confermare' ? ['bandiera', 'text-avviso'] : ['attesa', 'text-vivo']
  return (
    <span className="etichetta">
      <Icona forma={forma} className={tono} />
      {esito ? ESITI_RICERCA[esito] : STATI_APERTI[stato] ?? stato}
    </span>
  )
}

export function EtichettaDemo() {
  return (
    <span className="etichetta border-avviso/50 text-avviso" title="Scripted answers and invented people">
      <Icona forma="punti" /> Demo
    </span>
  )
}
