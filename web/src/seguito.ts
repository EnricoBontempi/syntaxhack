import { useEffect, useRef, useState } from 'react'

import { api } from './api'
import { useDati } from './ganci'
import type { Evento, Ricerca } from './tipi'

const RACCOLTA = 250 // ms: più eventi vicini, una sola lettura
const RITENTA = 3000
const RISERVA = 15_000 // lettura periodica, se gli eventi non passano

/** Una ricerca e il suo avanzamento dal vivo. Dopo una caduta si riparte dall'ultimo evento. */
export function useRicerca(id: string) {
  const { dati, errore, ricarica } = useDati<Ricerca>(() => api.ricerca(id), id)
  const [eventi, setEventi] = useState<Evento[]>([])
  const [collegato, setCollegato] = useState(true)
  const inizio = useRef(0)
  if (dati) inizio.current = Math.max(inizio.current, dati.ultimo_evento)
  const attiva = dati?.stato === 'requisiti' || dati?.stato === 'in_corso'

  useEffect(() => { inizio.current = 0; setEventi([]) }, [id])

  useEffect(() => {
    if (!attiva) return
    let fonte: EventSource | null = null
    let attesa: ReturnType<typeof setTimeout> | undefined
    let ritorno: ReturnType<typeof setTimeout> | undefined
    let finito = false
    let ultimo = inizio.current

    const aggiorna = () => {
      attesa ??= setTimeout(() => { attesa = undefined; void ricarica() }, RACCOLTA)
    }
    const apri = () => {
      fonte = new EventSource(api.eventi(id, ultimo))
      // Lo stato letto prima può essere più vecchio di `ultimo_evento`: aperto il filo, si rilegge.
      fonte.onopen = () => { setCollegato(true); aggiorna() }
      fonte.onmessage = (m: MessageEvent<string>) => {
        ultimo = Number(m.lastEventId) || ultimo
        const nuovo = JSON.parse(m.data) as Evento
        setEventi((prima) => [nuovo, ...prima].slice(0, 60))
        aggiorna()
      }
      fonte.addEventListener('fine', () => { finito = true; fonte?.close(); void ricarica() })
      fonte.onerror = () => {
        if (finito) return
        setCollegato(false)
        // Il browser riprova da solo; se ha chiuso del tutto, si riapre da qui.
        if (fonte?.readyState === EventSource.CLOSED) {
          void ricarica()
          ritorno = setTimeout(apri, RITENTA)
        }
      }
    }
    apri()
    const riserva = setInterval(() => void ricarica(), RISERVA)
    return () => {
      finito = true
      fonte?.close()
      clearTimeout(attesa)
      clearTimeout(ritorno)
      clearInterval(riserva)
    }
  }, [id, attiva, ricarica])

  return { ricerca: dati, errore, ricarica, eventi, collegato }
}
