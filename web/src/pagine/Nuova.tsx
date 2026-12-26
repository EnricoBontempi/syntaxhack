import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router'

import { api, ErroreApi } from '../api'
import { ErroreCampo, Attesa, MessaggioErrore } from '../componenti/Stati'
import { ESEMPIO } from '../esempio'
import { numero } from '../formato'
import { testoErrore, useDati, useTitolo } from '../ganci'
import type { Modo, Sistema } from '../tipi'
import { Mancanze } from './Sistema'

const MINIMO = 80
const MASSIMO = 20_000
const BOZZA = 'talent-dossier-bozza'
interface Bozza { titolo: string; testo: string; modo: Modo; finto: boolean | null }

/** La bozza resta in questa scheda del browser finché la ricerca non parte. */
function leggiBozza(): Partial<Bozza> {
  try { return JSON.parse(sessionStorage.getItem(BOZZA) ?? '{}') as Partial<Bozza> } catch { return {} }
}
const nuovaChiave = () => Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => b.toString(16).padStart(2, '0')).join('')

export function Nuova() {
  const { dati, errore, ricarica } = useDati(api.sistema, 'sistema')
  useTitolo('New search')
  if (!dati) return errore && errore.stato !== 401 ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa />
  return <Modulo s={dati} />
}

function Modulo({ s }: { s: Sistema }) {
  const vai = useNavigate()
  const [indirizzo] = useSearchParams()
  const daAltra = useLocation().state as Partial<Bozza> | null
  const [bozza, setBozza] = useState<Bozza>(() => {
    const b = { ...leggiBozza(), ...daAltra }
    const demo = indirizzo.has('demo') || !s.reale || (b.finto ?? false)
    return {
      titolo: b.titolo ?? (indirizzo.has('demo') ? ESEMPIO.titolo : ''), testo: b.testo ?? (indirizzo.has('demo') ? ESEMPIO.testo : ''),
      modo: s.ruolo === 'demo' ? 'demo' : b.modo ?? 'demo', finto: demo,
    }
  })
  const [errori, setErrori] = useState<{ titolo?: string; testo?: string; generale?: string }>({})
  const [uguale, setUguale] = useState('')
  const [invio, setInvio] = useState(false)
  const chiave = useRef(nuovaChiave())
  const occupato = useRef(false)

  useEffect(() => { try { sessionStorage.setItem(BOZZA, JSON.stringify(bozza)) } catch { /* senza memoria si lavora lo stesso */ } }, [bozza])
  const cambia = (parte: Partial<Bozza>) => {
    setBozza((b) => ({ ...b, ...parte }))
    setErrori({})
    setUguale('')
    chiave.current = nuovaChiave()
  }

  const parti = async (ancheSeUguale = false) => {
    if (occupato.current) return // due clic, una ricerca
    const [titolo, testo] = [bozza.titolo.trim(), bozza.testo.trim()]
    const trovati = {
      ...(titolo.length < 3 ? { titolo: 'Write the role, in at least 3 characters.' } : {}),
      ...(testo.length < MINIMO ? { testo: `Paste at least ${MINIMO} characters. There are ${testo.length} now.` } : {}),
    }
    setErrori(trovati)
    if (Object.keys(trovati).length) {
      document.getElementById('titolo' in trovati ? 'titolo' : 'testo')?.focus()
      return
    }
    occupato.current = true
    setInvio(true)
    try {
      const { id } = await api.nuova({
        titolo, testo, modo: bozza.modo, dimostrativa: bozza.finto ?? !s.reale, chiave: chiave.current, anche_se_uguale: ancheSeUguale,
      })
      sessionStorage.removeItem(BOZZA)
      vai(`/r/${id}/brief`)
    } catch (e) {
      const d = e instanceof ErroreApi ? e.dettaglio as { codice?: string; id?: string } | null : null
      if (d?.codice === 'gia_in_corso' && d.id) setUguale(d.id)
      else setErrori({ generale: testoErrore(e) })
      occupato.current = false
      setInvio(false)
    }
  }
  const lunghezza = bozza.testo.trim().length

  return (
    <div className="colonna py-8 md:py-12">
      <h1 className="titolo-1">New search</h1>
      <form
        noValidate className="mt-8 grid gap-x-14 gap-y-10 lg:grid-cols-[minmax(0,1fr)_23rem]"
        onSubmit={(e) => { e.preventDefault(); void parti() }}
      >
        <div>
          <label htmlFor="titolo" className="mb-1.5 block font-semibold">Role title</label>
          <input
            id="titolo" className="campo" value={bozza.titolo} maxLength={200} placeholder="Senior CFD Engineer"
            aria-invalid={!!errori.titolo} aria-describedby={errori.titolo ? 'errore-titolo' : undefined}
            onChange={(e) => cambia({ titolo: e.target.value })}
          />
          {errori.titolo && <ErroreCampo id="errore-titolo">{errori.titolo}</ErroreCampo>}

          <div className="mt-6 flex flex-wrap items-end justify-between gap-2">
            <label htmlFor="testo" className="font-semibold">Job description</label>
            <button type="button" className="bottone-testo" onClick={() => cambia(ESEMPIO)}>Use a sample</button>
          </div>
          <textarea
            id="testo" rows={16} className="campo mt-1 min-h-[16rem] resize-y" value={bozza.testo} maxLength={MASSIMO}
            aria-invalid={!!errori.testo} aria-describedby={errori.testo ? 'errore-testo aiuto-testo' : 'aiuto-testo'}
            onChange={(e) => cambia({ testo: e.target.value })}
          />
          {errori.testo && <ErroreCampo id="errore-testo">{errori.testo}</ErroreCampo>}
          <p id="aiuto-testo" className="piccolo mt-1.5 flex flex-wrap justify-between gap-x-6 text-tenue">
            <span>English or Italian. List the technical skills one per line: they become the requirements.</span>
            <span className="dato">{numero(lunghezza)} / {numero(MASSIMO)}</span>
          </p>
        </div>

        <div className="space-y-8">
          <Provenienza s={s} finto={bozza.finto ?? !s.reale} scegli={(finto) => cambia({ finto })} />
          <Ambito s={s} modo={bozza.modo} finto={bozza.finto ?? !s.reale} scegli={(modo) => cambia({ modo })} />
          <div>
            {uguale && (
              <div role="alert" className="piano mb-4 border-avviso/60 px-4 py-4">
                <p className="font-semibold">This search is already running.</p>
                <p className="piccolo mt-1 text-tenue">Same title, text and settings. Starting it again would do the same work twice.</p>
                <div className="mt-3 flex flex-wrap gap-2.5">
                  <Link className="bottone bottone-basso bottone-primo" to={`/r/${uguale}`}>Open the running search</Link>
                  <button type="button" className="bottone bottone-basso" onClick={() => void parti(true)}>Start another</button>
                </div>
              </div>
            )}
            {errori.generale && <div role="alert" className="mb-3"><ErroreCampo id="errore-generale">{errori.generale}</ErroreCampo></div>}
            <button type="submit" className="bottone bottone-primo w-full" disabled={invio}>
              {invio ? 'Reading…' : 'Read the requirements'}
            </button>
            <p className="piccolo mt-3 text-tenue">
              First we list the requirements. You correct them, then you start the search.
            </p>
          </div>
        </div>
      </form>
    </div>
  )
}

function Provenienza({ s, finto, scegli }: { s: Sistema; finto: boolean; scegli: (finto: boolean) => void }) {
  return (
    <fieldset>
      <legend className="mb-2 font-semibold">Sources</legend>
      <div className="space-y-2.5">
        <label className="scelta">
          <input type="radio" name="fonti" checked={!finto} disabled={!s.reale} onChange={() => scegli(false)} />
          <span>
            <span className="font-semibold">Real</span>
            <span className="piccolo block text-tenue">
              {s.fonti === 'ripeti' ? 'Real models on recorded answers from the archives.' : 'Real models and public archives. Results are about real people.'}
            </span>
          </span>
        </label>
        <label className="scelta">
          <input type="radio" name="fonti" checked={finto} onChange={() => scegli(true)} />
          <span>
            <span className="font-semibold">Demo</span>
            <span className="piccolo block text-tenue">
              The real engine with scripted answers and invented people. It covers fluid dynamics roles, like the sample. No cost.
            </span>
          </span>
        </label>
      </div>
      {!s.reale && (
        <details className="mt-3">
          <summary className="piccolo text-tenue underline decoration-bordo underline-offset-4">Why real sources are not available</summary>
          <div className="piccolo mt-2"><Mancanze s={s} /></div>
        </details>
      )}
    </fieldset>
  )
}

function Ambito({ s, modo, finto, scegli }: { s: Sistema; modo: Modo; finto: boolean; scegli: (m: Modo) => void }) {
  const costo = (m: Modo) => (finto ? '' : ` Spending cap $${s.ambiti[m].usd}.`)
  if (s.ruolo === 'demo') {
    return (
      <div>
        <p className="mb-1 font-semibold">Scope</p>
        <p className="piccolo text-tenue">Quick: up to 5 people examined.{costo('demo')}</p>
      </div>
    )
  }
  const voci: [Modo, string, string][] = [
    ['demo', 'Quick', 'Up to 5 people examined.'],
    ['completa', 'Full', '10 people examined, 10 more if fewer than 5 qualify.'],
  ]
  return (
    <fieldset>
      <legend className="mb-2 font-semibold">Scope</legend>
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-1">
        {voci.map(([id, nome, testo]) => (
          <label key={id} className="scelta">
            <input type="radio" name="modo" checked={modo === id} onChange={() => scegli(id)} />
            <span>
              <span className="font-semibold">{nome}</span>
              <span className="piccolo block text-tenue">{testo}{costo(id)}</span>
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}
