import { useState, type ReactNode } from 'react'
import { Link } from 'react-router'

import { api } from '../api'
import { ErroreCampo } from '../componenti/Stati'
import { testoErrore } from '../ganci'
import { motivoTurno } from '../testi'
import type { Ricerca } from '../tipi'

interface Spiegazione {
  titolo: string
  testo: ReactNode
  azione: 'correggi' | 'ripeti' | 'riprendi' | 'nuova'
}

/** La ricerca non è arrivata a un dossier: cosa è successo e cosa si può fare. */
export function Arresto({ ricerca: r, ricarica }: { ricerca: Ricerca; ricarica: () => Promise<void> }) {
  const { titolo, testo, azione } = spiega(r)
  return (
    <div className="colonna py-14 md:py-20">
      <p className="text-tenue">{r.titolo}</p>
      <h1 className="titolo-1 mt-2 max-w-[22ch]">{titolo}</h1>
      <div className="mt-5 max-w-[40rem] space-y-3">{testo}</div>
      <div className="mt-8 flex flex-wrap items-center gap-3">
        {azione === 'riprendi'
          ? <Riprendi id={r.id} ricarica={ricarica} />
          : (
            <Link
              to="/#new-search" className="bottone bottone-primo"
              state={azione === 'nuova' ? null : { titolo: r.titolo, testo: r.testo }}
            >
              {azione === 'correggi' ? 'Edit the job description' : azione === 'ripeti' ? 'Try again with the same text' : 'Start a new search'}
            </Link>
          )}
        <Link to="/" className="bottone">All dossiers</Link>
      </div>
      <details className="mt-12 max-w-[46rem] border-t border-filo pt-4">
        <summary className="font-semibold">Job description used</summary>
        <p className="mt-3 whitespace-pre-line text-tenue">{r.testo}</p>
      </details>
    </div>
  )
}

function spiega(r: Ricerca): Spiegazione {
  if (r.stato === 'annullata') {
    return {
      titolo: 'This search was cancelled', azione: 'ripeti',
      testo: <p>It was stopped before the requirements were confirmed. No source was consulted.</p>,
    }
  }
  if (r.stato === 'guasta') {
    return {
      titolo: 'The search was interrupted by a fault', azione: 'riprendi',
      testo: (
        <p>
          Something failed on our side, more than once. Everything completed so far is saved.
          Resuming starts from the last completed step and does not pay for it again.
        </p>
      ),
    }
  }
  if (r.stato === 'senza_fonti') return senzaFonti(r)
  if (r.motivo_stop === 'vago') {
    return {
      titolo: 'The job description is too vague to search', azione: 'correggi',
      testo: (
        <>
          <p>We could not find requirements specific enough to look for in papers and theses.</p>
          {r.cosa_manca && (
            <div>
              <h2 className="titolo-3 mt-5">What is missing</h2>
              <p lang={r.lingua ?? undefined}>{r.cosa_manca}</p>
            </div>
          )}
        </>
      ),
    }
  }
  if (r.motivo_stop === 'lingua') {
    return {
      titolo: 'This language is not supported yet', azione: 'correggi',
      testo: <p>Job descriptions can be in English or Italian. Paste a version in one of these languages.</p>,
    }
  }
  const turno = r.turni.find((t) => t.agente === 'requisiti' && t.stato === 'non_svolto')
  return {
    titolo: 'The requirements could not be read', azione: 'ripeti',
    testo: (
      <p>
        The step that reads the job description was not completed:{' '}
        {motivoTurno(turno?.motivo ?? r.motivo_stop)}. Your text is saved below.
      </p>
    ),
  }
}

function senzaFonti(r: Ricerca): Spiegazione {
  if (r.motivo_stop === 'fermata' || r.fermata) {
    return {
      titolo: 'Stopped before any source answered', azione: 'ripeti',
      testo: <p>You stopped the search before papers or theses had been read, so there is nothing to put in a dossier.</p>,
    }
  }
  return {
    titolo: 'No source answered', azione: 'ripeti',
    testo: (
      <p>
        We tried papers and theses several times, without success. A dossier without sources would
        be a guess, so we do not deliver one.
      </p>
    ),
  }
}

function Riprendi({ id, ricarica }: { id: string; ricarica: () => Promise<void> }) {
  const [errore, setErrore] = useState('')
  const [invio, setInvio] = useState(false)
  const riprendi = async () => {
    setInvio(true)
    setErrore('')
    try {
      await api.riprova(id)
    } catch (e) {
      setErrore(testoErrore(e))
    }
    await ricarica()
    setInvio(false)
  }
  return (
    <div>
      <button type="button" className="bottone bottone-primo" disabled={invio} onClick={() => void riprendi()}>
        {invio ? 'Resuming…' : 'Resume'}
      </button>
      {errore && <div role="alert"><ErroreCampo id="errore-riprova">{errore}</ErroreCampo></div>}
    </div>
  )
}
