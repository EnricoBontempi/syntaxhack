import { useCallback, useEffect, useRef, useState } from 'react'

import { api } from './api'
import { testoErrore } from './ganci'
import type { Valutazione } from './tipi'

const PAUSA = 700
export const VUOTA: Valutazione = { decisione: '', nota: '', requisiti: {} }
export type Salvataggio = 'fermo' | 'attesa' | 'salvo' | 'errore'

/** L'ultima scrittura partita: chi rilegge la aspetta, così non vede un giudizio vecchio. */
let ultima: Promise<unknown> = Promise.resolve()
export async function leggiValutazioni(ricerca: string) {
  await ultima
  return (await api.valutazioni(ricerca)).valutazioni
}

/** Il giudizio di chi legge su una persona: si salva da solo, una scrittura alla volta. */
export function useValutazione(ricerca: string, persona: string, iniziale: Valutazione) {
  const [v, setV] = useState(iniziale)
  const [stato, setStato] = useState<Salvataggio>('fermo')
  const [errore, setErrore] = useState('')
  const [temi, setTemi] = useState<string[]>([])
  const daSalvare = useRef<Valutazione | null>(null)
  const inVolo = useRef(false)
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined)

  const salva = useCallback(async () => {
    clearTimeout(timer.current)
    if (inVolo.current) return
    inVolo.current = true
    while (daSalvare.current) {
      const ora = daSalvare.current
      daSalvare.current = null
      setStato('attesa')
      try {
        const r = await api.valuta(ricerca, persona, ora)
        setTemi(r.temi ?? [])
        setErrore('')
        setStato('salvo')
      } catch (e) {
        // Ciò che non è stato salvato si tiene, a meno che nel frattempo sia stato riscritto.
        daSalvare.current ??= ora
        setErrore(testoErrore(e))
        setStato('errore')
        break
      }
    }
    inVolo.current = false
  }, [ricerca, persona])

  const cambia = (parte: Partial<Valutazione>) => {
    const nuova = { ...v, ...parte }
    setV(nuova)
    daSalvare.current = nuova
    setStato('attesa')
    clearTimeout(timer.current)
    timer.current = setTimeout(() => { ultima = salva() }, PAUSA)
  }
  const suRequisito = (id: string, parte: Partial<Valutazione['requisiti'][string]>) =>
    cambia({ requisiti: { ...v.requisiti, [id]: { ...(v.requisiti[id] ?? { parere: '', nota: '' }), ...parte } } })

  useEffect(() => {
    const subito = () => { ultima = salva() }
    window.addEventListener('pagehide', subito)
    return () => { window.removeEventListener('pagehide', subito); subito() }
  }, [salva])

  return { v, cambia, suRequisito, salva, stato, errore, temi }
}
export type Giudizio = ReturnType<typeof useValutazione>
