import { useEffect, useMemo, useRef, useState } from 'react'

import { api, ErroreApi } from '../api'
import { SchedaRequisito, type Modifica } from '../componenti/SchedaRequisito'
import { ErroreCampo } from '../componenti/Stati'
import { dollari } from '../formato'
import { testoErrore } from '../ganci'
import type { Giudizio, GiudizioFonti, Requisito, Ricerca, TipoRequisito } from '../tipi'

const GRUPPI: [TipoRequisito, string, string][] = [
  ['indispensabile', 'Essential', 'A person enters the dossier only if at least half of the verifiable ones are demonstrated.'],
  ['secondario', 'Secondary', 'Useful to compare people. They never exclude anyone.'],
]

export function Conferma({ ricerca, ricarica }: { ricerca: Ricerca; ricarica: () => Promise<void> }) {
  const iniziali = useMemo(() => ricerca.requisiti.filter((r) => !r.rifiutato), [ricerca.requisiti])
  const rifiutati = ricerca.requisiti.filter((r) => r.rifiutato)
  const [voci, setVoci] = useState<Modifica[]>(() => iniziali.map(inModifica))
  const [errori, setErrori] = useState<Record<string, string>>({})
  const [generali, setGenerali] = useState<string[]>([])
  const [invio, setInvio] = useState(false)
  const [annuncio, setAnnuncio] = useState('')
  const nuovi = useRef(0)
  const daMettereAFuoco = useRef('')

  useEffect(() => {
    if (!daMettereAFuoco.current) return
    document.getElementById(daMettereAFuoco.current)?.focus()
    daMettereAFuoco.current = ''
  })

  const cambia = (chiave: string, parte: Partial<Modifica>) => {
    setVoci((tutte) => tutte.map((v) => (v.chiave === chiave ? { ...v, ...parte } : v)))
    setErrori(({ [chiave]: _, ...resto }) => resto)
    if (parte.tipo) {
      daMettereAFuoco.current = `${chiave}-${parte.tipo}`
      setAnnuncio(`Moved to ${parte.tipo === 'indispensabile' ? 'Essential' : 'Secondary'}.`)
    }
  }
  const togli = (v: Modifica) => {
    setVoci((tutte) => tutte.filter((x) => x !== v))
    setAnnuncio('Requirement removed.')
    daMettereAFuoco.current = `aggiungi-${v.tipo}`
  }
  const aggiungi = (tipo: TipoRequisito) => {
    const chiave = `nuovo-${++nuovi.current}`
    setVoci((tutte) => [...tutte, { chiave, id: '', testo: '', tipo, termini: [], originale: null }])
    daMettereAFuoco.current = `${chiave}-testo`
  }

  const mostraErrori = (perVoce: Record<string, string>, altri: string[]) => {
    setErrori(perVoce)
    setGenerali(altri)
    const prima = Object.keys(perVoce)[0]
    daMettereAFuoco.current = prima ? `${prima}-testo` : 'errori-generali'
  }

  const conferma = async () => {
    const corti = Object.fromEntries(voci.filter((v) => v.testo.trim().length < 3)
      .map((v) => [v.chiave, 'Write the requirement, or remove it.']))
    if (Object.keys(corti).length) return mostraErrori(corti, [])
    setInvio(true)
    setErrori({})
    setGenerali([])
    const inOrdine = GRUPPI.flatMap(([tipo]) => voci.filter((v) => v.tipo === tipo))
    try {
      await api.conferma(ricerca.id, inOrdine.map(({ id, testo, tipo, termini }) => ({ id, testo: testo.trim(), tipo, termini })))
      await ricarica()
    } catch (e) {
      if (e instanceof ErroreApi && e.stato === 409) return ricarica()
      const [perVoce, altri] = leggiErrori(e, inOrdine)
      mostraErrori(perVoce, altri)
    }
    setInvio(false)
  }

  const conteggi = ricerca.giudizio?.conteggi ?? {}
  return (
    <div className="colonna py-12 md:py-16">
      <p className="text-tenue">{ricerca.titolo}</p>
      <h1 className="titolo-1 mt-2">Confirm the requirements</h1>
      <p className="mt-4 max-w-[40rem] text-tenue">
        This is what we read in the job description. Correct it, then start the search. The search
        terms are the words we will look for in papers and theses.
      </p>
      <p className="sr-only" role="status">{annuncio}</p>

      <div className="mt-10 grid gap-x-16 gap-y-12 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div>
          {/* Un solo elenco: così spostare un requisito di gruppo non lo ricrea. */}
          <ul>
            {GRUPPI.flatMap(([tipo, nome, spiega], n) => [
              <li key={tipo} className={n ? 'pt-12' : ''}>
                <h2 className="titolo-2">{nome}</h2>
                <p className="piccolo mt-1 text-tenue">{spiega}</p>
              </li>,
              ...voci.filter((v) => v.tipo === tipo).map((v) => (
                <SchedaRequisito
                  key={v.chiave} voce={v} lingua={ricerca.lingua} errore={errori[v.chiave]}
                  conteggi={v.id ? conteggi[v.id] : undefined}
                  cambia={(parte) => cambia(v.chiave, parte)} togli={() => togli(v)}
                />
              )),
              <li key={`${tipo}-aggiungi`} className="mt-5 border-t border-filo pt-4">
                <button id={`aggiungi-${tipo}`} type="button" className="bottone bottone-basso" onClick={() => aggiungi(tipo)}>
                  Add {tipo === 'indispensabile' ? 'an essential' : 'a secondary'} requirement
                </button>
              </li>,
            ])}
          </ul>
          <Rifiutati voci={rifiutati} lingua={ricerca.lingua} />
        </div>

        <aside aria-label="Before you confirm" className="self-start lg:sticky lg:top-6">
          <div className="border-t-2 border-inchiostro pt-4">
            {ricerca.giudizio && <SuFonti g={ricerca.giudizio} voci={iniziali} />}
            <p className="mt-5 border-t border-filo pt-4">
              People who do not publish papers or theses cannot be found this way.
            </p>
            <p className="mt-4 border-t border-filo pt-4">
              This search can spend up to <strong>{dollari(ricerca.spesa.tetto_usd ?? 0)}</strong>.{' '}
              <span className="text-tenue">
                It stops by itself at the cap. {ricerca.modo === 'demo'
                  ? 'Up to 5 people are examined.'
                  : 'It examines 10 people, and 10 more if fewer than 5 qualify.'}
              </span>
            </p>
            {generali.length > 0 && (
              <div id="errori-generali" role="alert" tabIndex={-1} className="mt-4 outline-none">
                {generali.map((e) => <ErroreCampo key={e} id={`errore-${e.length}`}>{e}</ErroreCampo>)}
              </div>
            )}
            {Object.keys(errori).length > 0 && (
              <div role="alert" className="mt-4">
                <ErroreCampo id="errore-voci">Some requirements need a change. See the notes beside them.</ErroreCampo>
              </div>
            )}
            <button type="button" className="bottone bottone-primo mt-6 w-full" disabled={invio} onClick={() => void conferma()}>
              {invio ? 'Starting…' : 'Confirm and search'}
            </button>
            <Annulla id={ricerca.id} ricarica={ricarica} />
          </div>
        </aside>
      </div>
    </div>
  )
}

const inModifica = (r: Requisito): Modifica =>
  ({ chiave: r.id, id: r.id, testo: r.testo, tipo: r.tipo, termini: r.termini, originale: r })

/** Gli errori del server, accanto al requisito a cui si riferiscono. */
function leggiErrori(e: unknown, voci: Modifica[]): [Record<string, string>, string[]] {
  const dettaglio = e instanceof ErroreApi && e.stato === 422 ? e.dettaglio : null
  const perVoce: Record<string, string> = {}
  const altri: string[] = []
  if (dettaglio && typeof dettaglio === 'object' && 'errori' in dettaglio) {
    for (const x of dettaglio.errori as { requisito: string; motivo: string }[]) {
      const voce = x.requisito && voci.find((v) => v.testo.trim() === x.requisito && !perVoce[v.chiave])
      if (voce) perVoce[voce.chiave] = x.motivo
      else altri.push(x.requisito ? `${x.requisito}: ${x.motivo}` : x.motivo)
    }
  } else if (Array.isArray(dettaglio)) {
    for (const x of dettaglio as { loc: (string | number)[] }[]) {
      const voce = voci[Number(x.loc[2])]
      if (voce) perVoce[voce.chiave] = 'Too long: use at most 300 characters, and at most 8 search terms.'
      else altri.push('Keep at most 10 requirements, 6 essential.')
    }
  } else altri.push(testoErrore(e))
  return [perVoce, altri]
}

const GIUDIZI: Record<Giudizio, [string, (soglia: number) => string]> = {
  adatte: ['Papers and theses suit this role', (n) => `Every essential requirement has at least ${n} works to look at.`],
  in_parte: ['Papers and theses suit this role only in part', (n) => `Some essential requirements have fewer than ${n} works. You can go ahead: the limit will be written in the dossier.`],
  poco_adatte: ['Papers and theses are a poor fit for this role', (n) => `Most essential requirements have fewer than ${n} works. You can go ahead, but expect few people. The limit will be written in the dossier.`],
  sconosciuto: ['We could not estimate the source fit', () => 'An archive did not answer while we were counting. You can go ahead: the limit will be written in the dossier.'],
}

function SuFonti({ g, voci }: { g: GiudizioFonti; voci: Requisito[] }) {
  const [titolo, spiega] = GIUDIZI[g.giudizio]
  const contati = voci.filter((r) => g.conteggi[r.id])
  return (
    <section aria-labelledby="fonti">
      <h2 id="fonti" className="titolo-3">{titolo}</h2>
      <p className="mt-1.5 text-tenue">{spiega(g.soglia)}</p>
      {contati.length > 0 && (
        <p className="piccolo mt-2 text-tenue">The number of works is written beside each requirement.</p>
      )}
    </section>
  )
}

function Rifiutati({ voci, lingua }: { voci: Requisito[]; lingua: string | null }) {
  if (!voci.length) return null
  return (
    <section aria-labelledby="rifiutati" className="mt-14">
      <h2 id="rifiutati" className="titolo-2">Not allowed</h2>
      <p className="piccolo mt-1 text-tenue">
        We never use age, health, origin, family or opinions to choose a person. These lines will be ignored.
      </p>
      <ul className="mt-4 border-t border-filo" lang={lingua ?? undefined}>
        {voci.map((r) => (
          <li key={r.id} className="border-b border-filo py-4">
            <p className="line-through decoration-tenue">{r.testo}</p>
            <p className="mt-1 text-errore">{r.motivo_rifiuto}</p>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Annulla({ id, ricarica }: { id: string; ricarica: () => Promise<void> }) {
  const annulla = async () => {
    await api.ferma(id).catch(() => {})
    await ricarica()
  }
  return (
    <button type="button" className="piccolo mt-3 min-h-9 w-full text-tenue underline underline-offset-4 hover:text-inchiostro" onClick={() => void annulla()}>
      Cancel this search
    </button>
  )
}
