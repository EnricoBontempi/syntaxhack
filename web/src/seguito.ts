import { useCallback, useEffect, useRef, useState } from 'react'

import { api } from './api'
import { useDati } from './ganci'
import type { Evento, Quadro, Ricerca } from './tipi'

const RACCOLTA = 600 // ms: più eventi vicini, una sola lettura
const RITENTA = 3000
const RISERVA = 15_000 // lettura periodica, se gli eventi non passano

/** Eventi in ordine e senza doppioni: quelli letti dal registro e quelli arrivati dal vivo. */
function unisci(prima: Evento[], altri: Evento[]): Evento[] {
  if (!altri.length) return prima
  const ultimo = prima.at(-1)?.id ?? 0
  if (altri.length === 1 && altri[0]!.id > ultimo) return [...prima, altri[0]!]
  return [...new Map([...prima, ...altri].map((e) => [e.id, e])).values()].sort((a, b) => a.id - b.id)
}

/** Una ricerca e il suo avanzamento dal vivo. Il lavoro sta sul server: qui lo si guarda soltanto,
 *  quindi dopo un ricaricamento o una caduta si riprende dal registro, senza buchi. */
export function useRicerca(id: string) {
  const { dati, errore, ricarica: rileggi } = useDati<Ricerca>(() => api.ricerca(id), id)
  const [quadro, setQuadro] = useState<Quadro | null>(null)
  const [eventi, setEventi] = useState<Evento[]>([])
  const [altri, setAltri] = useState(false)
  const [letto, setLetto] = useState(false)
  const [collegato, setCollegato] = useState(true)
  const attiva = dati?.stato === 'requisiti' || dati?.stato === 'in_corso'
  const esiste = dati !== null
  const ultimo = useRef(0)
  ultimo.current = Math.max(ultimo.current, eventi.at(-1)?.id ?? 0)

  const ricarica = useCallback(async () => {
    await Promise.all([rileggi(), api.attivita(id).then(setQuadro, () => {})])
  }, [id, rileggi])

  useEffect(() => {
    if (!esiste) return
    let vivo = true
    void api.attivita(id).then((q) => { if (vivo) setQuadro(q) }, () => {})
    void api.registro(id).then((r) => {
      if (!vivo) return
      setEventi((prima) => unisci(prima, r.eventi))
      setAltri(r.altri)
      setLetto(true)
    }, () => { if (vivo) setLetto(true) })
    return () => { vivo = false }
  }, [id, esiste])

  useEffect(() => {
    if (!attiva || !letto) return
    let fonte: EventSource | null = null
    let attesa: ReturnType<typeof setTimeout> | undefined
    let ritorno: ReturnType<typeof setTimeout> | undefined
    let finito = false
    const aggiorna = () => {
      attesa ??= setTimeout(() => { attesa = undefined; void ricarica() }, RACCOLTA)
    }
    const apri = () => {
      fonte = new EventSource(api.eventi(id, ultimo.current))
      fonte.onopen = () => { setCollegato(true); aggiorna() }
      fonte.onmessage = (m: MessageEvent<string>) => {
        const numero = Number(m.lastEventId)
        const nuovo = { ...(JSON.parse(m.data) as Omit<Evento, 'id'>), id: numero } as Evento
        ultimo.current = Math.max(ultimo.current, numero)
        setEventi((prima) => unisci(prima, [nuovo]))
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
  }, [id, attiva, letto, ricarica])

  const caricaPrima = useCallback(async () => {
    const r = await api.registro(id, eventi[0]?.id)
    setEventi((prima) => unisci(r.eventi, prima))
    setAltri(r.altri)
  }, [id, eventi])

  return { ricerca: dati, errore, ricarica, quadro, eventi, altri, caricaPrima, collegato, attiva }
}

export type Seguito = ReturnType<typeof useRicerca>
