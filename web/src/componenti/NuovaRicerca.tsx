import { useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router'

import { api } from '../api'
import { ESEMPIO } from '../esempio'
import { testoErrore } from '../ganci'
import type { Modo, Ruolo } from '../tipi'
import { ErroreCampo } from './Stati'

const MINIMO = 80
const MASSIMO = 20_000

export function NuovaRicerca({ ruolo }: { ruolo: Ruolo }) {
  const partenza = useLocation().state as { titolo?: string; testo?: string } | null
  const vai = useNavigate()
  const [titolo, setTitolo] = useState(partenza?.titolo ?? '')
  const [testo, setTesto] = useState(partenza?.testo ?? '')
  const [modo, setModo] = useState<Modo>(ruolo === 'team' ? 'completa' : 'demo')
  const [errori, setErrori] = useState<{ titolo?: string; testo?: string; invio?: string }>({})
  const [invio, setInvio] = useState(false)
  const campoTitolo = useRef<HTMLInputElement>(null)
  const campoTesto = useRef<HTMLTextAreaElement>(null)

  const esempio = () => {
    setTitolo(ESEMPIO.titolo)
    setTesto(ESEMPIO.testo)
    setErrori({})
    campoTesto.current?.focus({ preventScroll: true })
  }

  const manda = async (e: React.FormEvent) => {
    e.preventDefault()
    const nuovi = controlla(titolo.trim(), testo.trim())
    setErrori(nuovi)
    if (nuovi.titolo) return campoTitolo.current?.focus()
    if (nuovi.testo) return campoTesto.current?.focus()
    setInvio(true)
    try {
      const { id } = await api.nuova(titolo.trim(), testo.trim(), modo)
      vai(`/r/${id}`)
    } catch (errore) {
      setErrori({ invio: testoErrore(errore) })
      setInvio(false)
    }
  }

  return (
    <section id="new-search" aria-labelledby="nuova" className="border-t border-inchiostro pt-8">
      <div className="grid gap-x-16 gap-y-8 lg:grid-cols-[17rem_minmax(0,1fr)]">
        <div>
          <h2 id="nuova" className="titolo-2">New search</h2>
          <p className="mt-3 max-w-[34rem] text-tenue">
            Paste the job description as it is. You will see the requirements we read in it, and
            you can correct them. Nothing is searched until you confirm.
          </p>
          <p className="mt-4">
            No text at hand?{' '}
            <button type="button" className="collegamento min-h-8" onClick={esempio}>Use a sample</button>
          </p>
        </div>
        <form onSubmit={(e) => void manda(e)} noValidate className="grid max-w-[46rem] gap-6">
          <div>
            <label htmlFor="titolo" className="mb-1.5 block font-semibold">Job title</label>
            <input
              ref={campoTitolo} id="titolo" className="campo" value={titolo} maxLength={200}
              autoComplete="off" aria-invalid={!!errori.titolo}
              aria-describedby={errori.titolo ? 'errore-titolo' : undefined}
              onChange={(e) => setTitolo(e.target.value)}
            />
            {errori.titolo && <ErroreCampo id="errore-titolo">{errori.titolo}</ErroreCampo>}
          </div>
          <div>
            <label htmlFor="testo" className="mb-1.5 block font-semibold">Job description</label>
            <textarea
              ref={campoTesto} id="testo" className="campo min-h-64 resize-y" rows={11} value={testo}
              maxLength={MASSIMO} aria-invalid={!!errori.testo}
              aria-describedby={errori.testo ? 'errore-testo' : 'aiuto-testo'}
              onChange={(e) => setTesto(e.target.value)}
            />
            {errori.testo
              ? <ErroreCampo id="errore-testo">{errori.testo}</ErroreCampo>
              : <p id="aiuto-testo" className="piccolo mt-1.5 text-tenue">In English or Italian. The dossier will use the same language.</p>}
          </div>
          {ruolo === 'team' ? <Modi modo={modo} cambia={setModo} /> : (
            <p className="piccolo text-tenue">
              Demo search: up to 5 people examined, spending cap $5.
            </p>
          )}
          <div>
            <button type="submit" className="bottone bottone-primo" disabled={invio}>
              {invio ? 'Sending…' : 'Read the requirements'}
            </button>
            {errori.invio && <div role="alert"><ErroreCampo id="errore-invio">{errori.invio}</ErroreCampo></div>}
          </div>
        </form>
      </div>
    </section>
  )
}

function controlla(titolo: string, testo: string) {
  return {
    ...(titolo.length < 3 && { titolo: 'Write the job title.' }),
    ...(testo.length < MINIMO && {
      testo: testo ? 'This text is too short. Add the skills the role needs.' : 'Paste the job description.',
    }),
  }
}

const MODI: [Modo, string, string][] = [
  ['completa', 'Full search', 'up to 20 people examined, cap $12'],
  ['demo', 'Demo', '5 people, cap $5'],
]

function Modi({ modo, cambia }: { modo: Modo; cambia: (m: Modo) => void }) {
  return (
    <fieldset>
      <legend className="mb-1.5 font-semibold">Type of search</legend>
      <div className="grid gap-x-8 sm:grid-flow-col sm:justify-start">
        {MODI.map(([valore, nome, spiega]) => (
          <label key={valore} className="flex min-h-11 items-center gap-2.5">
            <input
              type="radio" name="modo" className="size-4 accent-accento" checked={modo === valore}
              onChange={() => cambia(valore)}
            />
            <span>{nome} <span className="piccolo text-tenue">({spiega})</span></span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}
