import { useLayoutEffect, useRef, useState } from 'react'

import { numero } from '../formato'
import type { Fonte, Requisito, TipoRequisito } from '../tipi'
import { Segno } from './Segni'
import { ErroreCampo } from './Stati'

export interface Modifica {
  chiave: string
  id: string
  testo: string
  tipo: TipoRequisito
  termini: string[]
  originale: Requisito | null
}

const MASSIMO_TERMINI = 8
const TIPI: [TipoRequisito, string][] = [['indispensabile', 'Essential'], ['secondario', 'Secondary']]

export function SchedaRequisito({ voce: v, conteggi, errore, lingua, cambia, togli }: {
  voce: Modifica
  conteggi: Record<Fonte, number | null> | undefined
  errore: string | undefined
  lingua: string | null
  cambia: (parte: Partial<Modifica>) => void
  togli: () => void
}) {
  const nome = v.testo.trim() || 'new requirement'
  const citazione = v.originale?.citazione
  return (
    <li className="mt-5 border-t border-filo pt-5">
      <label className="sr-only" htmlFor={`${v.chiave}-testo`}>Requirement</label>
      <Testo voce={v} lingua={lingua} errore={errore} cambia={cambia} />
      {errore && <ErroreCampo id={`${v.chiave}-errore`}>{errore}</ErroreCampo>}
      {citazione && citazione !== v.testo && (
        <p className="piccolo mt-1.5 text-tenue" lang={lingua ?? undefined}>
          <span lang="en">In the job description:</span> “{citazione}”
        </p>
      )}
      <Verificabile voce={v} conteggi={conteggi} lingua={lingua} />
      <Termini voce={v} nome={nome} cambia={cambia} />
      <div className="mt-3 flex flex-wrap items-center gap-x-6 gap-y-1">
        <fieldset className="flex flex-wrap gap-x-5">
          <legend className="sr-only">Type of “{nome}”</legend>
          {TIPI.map(([tipo, etichetta]) => (
            <label key={tipo} className="piccolo inline-flex min-h-9 items-center gap-2">
              <input
                type="radio" id={`${v.chiave}-${tipo}`} name={`${v.chiave}-tipo`} className="size-4 accent-accento"
                checked={v.tipo === tipo} onChange={() => cambia({ tipo })}
              />
              {etichetta}
            </label>
          ))}
        </fieldset>
        <button
          type="button" className="piccolo min-h-9 text-tenue underline underline-offset-4 hover:text-inchiostro"
          onClick={togli} aria-label={`Remove “${nome}”`}
        >
          Remove
        </button>
      </div>
    </li>
  )
}

function Testo({ voce: v, lingua, errore, cambia }: {
  voce: Modifica; lingua: string | null; errore: string | undefined; cambia: (p: Partial<Modifica>) => void
}) {
  const rif = useRef<HTMLTextAreaElement>(null)
  useLayoutEffect(() => {
    const adatta = () => {
      const campo = rif.current
      if (!campo) return
      campo.style.height = 'auto'
      campo.style.height = `${campo.scrollHeight + 2}px`
    }
    adatta()
    void document.fonts.ready.then(adatta)
    window.addEventListener('resize', adatta)
    return () => window.removeEventListener('resize', adatta)
  }, [v.testo])
  return (
    <textarea
      ref={rif} id={`${v.chiave}-testo`} rows={1} className="campo resize-none text-[1.0625rem] font-semibold"
      value={v.testo} maxLength={300} lang={lingua ?? undefined} placeholder="Describe one skill or experience"
      aria-invalid={!!errore} aria-describedby={errore ? `${v.chiave}-errore` : undefined}
      onChange={(e) => cambia({ testo: e.target.value.replace(/\n/g, ' ') })}
    />
  )
}

function Verificabile({ voce: v, conteggi, lingua }: {
  voce: Modifica; conteggi: Record<Fonte, number | null> | undefined; lingua: string | null
}) {
  if (!v.termini.length) {
    return (
      <div className="piccolo mt-2.5">
        <Segno forma="punti">Papers and theses cannot verify this.</Segno>{' '}
        {v.originale?.perche_no && <span lang={lingua ?? undefined}>{v.originale.perche_no}</span>}{' '}
        <span className="text-tenue">Without search terms it is not searched, only listed for you to check in person.</span>
      </div>
    )
  }
  const cambiati = !v.originale || v.termini.join('|') !== v.originale.termini.join('|')
  return (
    <p className="piccolo mt-2.5">
      <Segno forma="pieno" tono="text-accento">Can be verified</Segno>
      <span className="text-tenue">
        {cambiati ? ' · works will be counted again when you confirm'
          : conteggi?.paper === 0 && conteggi.tesi === 0 ? ' · no works contain these terms yet: try other words'
            : conteggi ? ` · ${quanti(conteggi.paper, 'paper')}, ${quanti(conteggi.tesi, 'thesis')}` : ''}
      </span>
    </p>
  )
}

function quanti(n: number | null, nome: 'paper' | 'thesis'): string {
  const molti = nome === 'paper' ? 'papers' : 'theses'
  if (n === null) return `${molti} could not be counted`
  return n === 1 ? `1 ${nome}` : `${n ? numero(n) : 'no'} ${molti}`
}

function Termini({ voce: v, nome, cambia }: { voce: Modifica; nome: string; cambia: (p: Partial<Modifica>) => void }) {
  const [nuovo, setNuovo] = useState('')
  const campo = useRef<HTMLInputElement>(null)
  const pieno = v.termini.length >= MASSIMO_TERMINI

  const aggiungi = () => {
    const pezzi = nuovo.split(',').map((t) => t.trim()).filter(Boolean)
    if (pezzi.length) cambia({ termini: [...new Set([...v.termini, ...pezzi])].slice(0, MASSIMO_TERMINI) })
    setNuovo('')
  }
  const togli = (termine: string) => {
    cambia({ termini: v.termini.filter((t) => t !== termine) })
    campo.current?.focus()
  }
  return (
    <div className="mt-3">
      <span className="sr-only" id={`${v.chiave}-termini`}>Search terms for “{nome}”</span>
      <ul aria-labelledby={`${v.chiave}-termini`} className="flex flex-wrap items-center gap-2">
        {v.termini.map((t) => (
          <li key={t} className="piccolo inline-flex max-w-full items-stretch rounded-[3px] bg-velo">
            <span className="min-w-0 py-1 pl-2.5 [overflow-wrap:anywhere]">{t}</span>
            <button
              type="button" onClick={() => togli(t)} aria-label={`Remove search term ${t}`}
              className="grid min-h-8 w-8 place-items-center text-tenue hover:text-inchiostro"
            >
              <svg viewBox="0 0 10 10" className="size-2.5" aria-hidden="true"><path d="m1 1 8 8M9 1 1 9" stroke="currentColor" strokeWidth="1.5" /></svg>
            </button>
          </li>
        ))}
        <li className={pieno ? 'sr-only' : ''}>
          <input
            ref={campo} value={nuovo} maxLength={80} placeholder="Add a search term" aria-label={`Add a search term for “${nome}”`}
            className="campo piccolo min-h-8 w-44 py-1" onChange={(e) => setNuovo(e.target.value)} onBlur={aggiungi}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); aggiungi() }
            }}
          />
        </li>
      </ul>
    </div>
  )
}
