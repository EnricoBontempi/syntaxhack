import { useState, type ReactNode } from 'react'
import { Link } from 'react-router'

import { api } from '../api'
import { Icona } from '../componenti/Segni'
import { ErroreCampo } from '../componenti/Stati'
import { testoErrore } from '../ganci'
import { motivoTurno } from '../testi'
import type { Ricerca } from '../tipi'

interface Spiegazione {
  titolo: string
  testo: ReactNode
  azione: 'correggi' | 'ripeti' | 'riprendi' | 'sistema'
}

/** La ricerca non è arrivata a un dossier: cosa è successo e cosa si può fare. */
export function Arresto({ ricerca: r, ricarica }: { ricerca: Ricerca; ricarica: () => Promise<void> }) {
  const { titolo, testo, azione } = spiega(r)
  const grave = r.esito === 'fallita' || r.esito === 'senza_fonti'
  return (
    <section aria-labelledby="arresto" className={`piano mb-8 px-5 py-6 sm:px-7 ${grave ? 'border-errore/60' : ''}`}>
      <h1 id="arresto" className="titolo-2 flex items-baseline gap-2.5">
        <Icona forma={grave ? 'errore' : 'fermo'} className={`translate-y-0.5 ${grave ? 'text-errore' : 'text-tenue'}`} /> {titolo}
      </h1>
      <div className="mt-2.5 max-w-[44rem] space-y-3">{testo}</div>
      <div className="mt-5 flex flex-wrap items-center gap-3">
        {azione === 'riprendi' && <Riprendi id={r.id} ricarica={ricarica} />}
        {(azione === 'correggi' || azione === 'ripeti') && (
          <Link to="/new" className="bottone bottone-primo" state={{ titolo: r.titolo, testo: r.testo, modo: r.modo, finto: r.finto }}>
            {azione === 'correggi' ? 'Edit the job description' : 'Try again with the same text'}
          </Link>
        )}
        {azione === 'sistema' && <Link to="/system" className="bottone bottone-primo">See what is needed</Link>}
        <Link to="/" className="bottone">All searches</Link>
      </div>
    </section>
  )
}

function spiega(r: Ricerca): Spiegazione {
  if (r.stato === 'annullata') {
    return {
      titolo: 'This search was cancelled', azione: 'ripeti',
      testo: <p>It was stopped before the requirements were confirmed. No source was consulted.</p>,
    }
  }
  if (r.servizi_assenti) {
    return {
      titolo: 'This server cannot continue a real search', azione: 'sistema',
      testo: (
        <p>
          The search started with real models and sources, which are not connected here. It was
          stopped instead of being completed with invented answers. What was found is kept.
        </p>
      ),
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
