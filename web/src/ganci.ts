import { useCallback, useEffect, useRef, useState } from 'react'

import { ErroreApi } from './api'

export function useTitolo(titolo: string): void {
  useEffect(() => {
    document.title = titolo ? `${titolo} · Talent Dossier` : 'Talent Dossier'
  }, [titolo])
}

export const testoErrore = (e: unknown) =>
  e instanceof ErroreApi ? e.message : 'Something went wrong. Try again in a moment.'

/** Legge una volta, e di nuovo quando si chiama `ricarica`. I dati vecchi restano a schermo. */
export function useDati<T>(leggi: () => Promise<T>, chiave: string) {
  const [dati, setDati] = useState<T | null>(null)
  const [errore, setErrore] = useState<ErroreApi | null>(null)
  const ultima = useRef(leggi)
  ultima.current = leggi
  const giro = useRef(0)

  const ricarica = useCallback(async () => {
    const mio = ++giro.current
    try {
      const nuovi = await ultima.current()
      if (mio !== giro.current) return
      setDati(nuovi)
      setErrore(null)
    } catch (e) {
      if (mio === giro.current) setErrore(e instanceof ErroreApi ? e : new ErroreApi(0, testoErrore(e)))
    }
  }, [])

  useEffect(() => {
    setDati(null)
    setErrore(null)
    void ricarica()
    return () => { giro.current++ }
  }, [chiave, ricarica])

  return { dati, errore, ricarica }
}

/** L'ora, aggiornata ogni secondo finché serve. */
export function useOra(attiva: boolean): number {
  const [ora, setOra] = useState(() => Date.now())
  useEffect(() => {
    if (!attiva) return
    const t = setInterval(() => setOra(Date.now()), 1000)
    return () => clearInterval(t)
  }, [attiva])
  return ora
}

/** Ripete finché serve; si ferma quando la pagina non si vede. */
export function usePeriodico(fai: () => void, ogni: number, attivo: boolean): void {
  const ultima = useRef(fai)
  ultima.current = fai
  useEffect(() => {
    if (!attivo) return
    const t = setInterval(() => { if (!document.hidden) ultima.current() }, ogni)
    return () => clearInterval(t)
  }, [ogni, attivo])
}
