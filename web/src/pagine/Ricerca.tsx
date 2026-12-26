import { useEffect, useRef } from 'react'
import { useParams } from 'react-router'

import { useFinto } from '../componenti/Cornice'
import { Icona } from '../componenti/Segni'
import { Attesa, MessaggioErrore } from '../componenti/Stati'
import { useTitolo } from '../ganci'
import { useRicerca } from '../seguito'
import type { Ricerca as DatiRicerca, StatoRicerca } from '../tipi'
import { Arresto } from './Arresto'
import { Avanzamento } from './Avanzamento'
import { Conferma } from './Conferma'
import { PaginaDossier } from './Dossier'
import { NonTrovata } from './NonTrovata'

const TITOLI: Record<StatoRicerca, string> = {
  requisiti: 'Reading', da_confermare: 'Confirm requirements', in_corso: 'Searching',
  finita: 'Dossier', non_partita: 'Not started', senza_fonti: 'Stopped',
  annullata: 'Cancelled', guasta: 'Interrupted',
}

/** Un solo indirizzo: mostra ciò che serve secondo lo stato della ricerca. */
export function PaginaRicerca() {
  const { id = '' } = useParams()
  return <Una key={id} id={id} />
}

function Una({ id }: { id: string }) {
  const { ricerca, errore, ricarica, eventi, collegato } = useRicerca(id)
  useFinto(ricerca?.finto)
  useTitolo(ricerca ? `${TITOLI[ricerca.stato]}: ${ricerca.titolo}` : 'Search')
  const annuncio = useCambioStato(ricerca?.stato)

  if (!ricerca) {
    if (errore?.stato === 404) {
      return <NonTrovata titolo="This search does not exist" testo="It may have been deleted: searches and dossiers are kept for 90 days." />
    }
    if (errore && errore.stato !== 401) return <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} />
    return <Attesa />
  }
  return (
    <>
      <p className="sr-only" role="status">{annuncio}</p>
      <Vista ricerca={ricerca} ricarica={ricarica} eventi={eventi} collegato={collegato && !errore} />
    </>
  )
}

type Seguito = ReturnType<typeof useRicerca>
type Dati = Pick<Seguito, 'ricarica' | 'eventi' | 'collegato'> & { ricerca: DatiRicerca }

function Vista({ ricerca, ricarica, eventi, collegato }: Dati) {
  switch (ricerca.stato) {
    case 'requisiti': return <Estrazione titolo={ricerca.titolo} />
    case 'da_confermare': return <Conferma ricerca={ricerca} ricarica={ricarica} />
    case 'in_corso': return <Avanzamento ricerca={ricerca} eventi={eventi} collegato={collegato} ricarica={ricarica} />
    case 'finita': return <PaginaDossier ricerca={ricerca} />
    default: return <Arresto ricerca={ricerca} ricarica={ricarica} />
  }
}

/** Quando la pagina cambia da sola si riparte dall'alto e lo si dice a chi non vede. */
function useCambioStato(stato: StatoRicerca | undefined): string {
  const prima = useRef(stato)
  const cambiato = useRef('')
  if (stato && prima.current && stato !== prima.current) cambiato.current = `${TITOLI[stato]}.`
  useEffect(() => {
    if (stato && prima.current && stato !== prima.current) {
      window.scrollTo({ top: 0, behavior: 'instant' })
      document.getElementById('contenuto')?.focus({ preventScroll: true })
    }
    prima.current = stato
  }, [stato])
  return cambiato.current
}

function Estrazione({ titolo }: { titolo: string }) {
  return (
    <div className="colonna py-14 md:py-20">
      <p className="text-tenue">{titolo}</p>
      <h1 className="titolo-1 mt-2">Reading the job description</h1>
      <p className="mt-5 flex max-w-[38rem] items-baseline gap-2.5" role="status">
        <Icona forma="attesa" className="translate-y-0.5 text-accento" />
        <span>
          We are listing the requirements and counting how many papers and theses exist on each.
          This usually takes less than a minute. Nothing is searched until you confirm.
        </span>
      </p>
    </div>
  )
}
