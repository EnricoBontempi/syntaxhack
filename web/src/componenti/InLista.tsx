import type { ReactNode } from 'react'

import { motivoTurno } from '../testi'
import type { PersonaInLista, Ricerca, Turno } from '../tipi'
import { Segno } from './Segni'

type Passo = { stato: 'fatto' | 'ora' | 'attesa' | 'saltato' | 'inutile' | 'bloccato'; motivo?: string | null }

/** Le persone in lista e i passi di ognuna: due esami, lo scettico, al massimo due scambi. */
export function InLista({ r }: { r: Ricerca }) {
  if (!r.persone.length) {
    return (
      <section aria-labelledby="lista" className="mt-14">
        <h2 id="lista" className="titolo-2">Shortlist</h2>
        <p className="mt-3 text-tenue">The people to examine will appear here, once the abstracts have been read.</p>
      </section>
    )
  }
  const secondoGruppo = r.persone.length > r.per_gruppo
  const esame = (p: PersonaInLista) => (p.ordine ?? 0) <= r.per_gruppo || p.turni.length > 0 || p.stato !== 'in_lista'
  const riserva = r.persone.filter((p) => !esame(p))
  return (
    <section aria-labelledby="lista" className="mt-14">
      <h2 id="lista" className="titolo-2">Shortlist</h2>
      <p className="mt-1.5 max-w-[44rem] text-tenue">
        Each person is examined for competence and career, separately. Then the skeptic checks both
        and can raise objections, in two exchanges at most.
        {secondoGruppo && r.modo === 'completa' &&
          ` People after number ${r.per_gruppo} are examined only if fewer than 5 of the first ${r.per_gruppo} qualify.`}
        {secondoGruppo && r.modo === 'demo' && ` A demo search examines the first ${r.per_gruppo} only.`}
      </p>
      <table className="tabella impilata mt-4">
        <thead>
          <tr>
            <th scope="col">Person</th>
            {['Competence', 'Career', 'Skeptic', 'Exchange 1', 'Exchange 2'].map((x) => <th key={x} scope="col" className="w-[7.5rem]">{x}</th>)}
            <th scope="col" className="w-[13rem]">Result</th>
          </tr>
        </thead>
        <tbody>
          {r.persone.filter(esame).map((p) => <Riga key={p.id} p={p} lingua={r.lingua} ferma={r.fermata} />)}
        </tbody>
      </table>
      {riserva.length > 0 && (
        <p className="mt-4 max-w-[60rem] text-tenue">
          Also on the list, not examined{r.modo === 'completa' && ' for now'}:{' '}
          {riserva.map((p) => `${p.ordine}. ${p.nome}`).join(', ')}.
        </p>
      )}
    </section>
  )
}

function Riga({ p, lingua, ferma }: { p: PersonaInLista; lingua: string | null; ferma: boolean }) {
  const iniziata = p.turni.length > 0
  const conclusa = p.stato !== 'in_lista'
  const passi = passiDi(p)
  return (
    <tr className={iniziata || conclusa ? '' : 'text-tenue'}>
      <th scope="row" className="!font-normal">
        <span className="font-semibold">{p.ordine}. {p.nome}</span>
        {p.ente && <span className="piccolo block text-tenue">{p.ente}</span>}
      </th>
      {iniziata || conclusa
        ? passi.map(([nome, passo]) => <td key={nome} data-nome={nome}><SegnoPasso passo={passo} /></td>)
        : <td colSpan={5} className="max-md:!hidden" />}
      <td data-nome="Result">
        {p.stato === 'valida' ? <Segno forma="pieno" tono="text-accento font-semibold">Qualifies</Segno>
          : p.stato === 'non_valida' ? (
            <span>
              <Segno forma="vuoto">Does not qualify</Segno>
              <span className="piccolo block text-tenue" lang={lingua ?? undefined}>{p.motivo}</span>
            </span>
          ) : iniziata ? <Segno forma="attesa">Being examined</Segno>
            : <span className="text-tenue">{ferma ? 'Not examined' : 'Waiting'}</span>}
      </td>
    </tr>
  )
}

function SegnoPasso({ passo }: { passo: Passo }): ReactNode {
  switch (passo.stato) {
    case 'fatto': return <Segno forma="pieno">Done</Segno>
    case 'ora': return <Segno forma="attesa">Now</Segno>
    case 'saltato':
      return (
        <span>
          <Segno forma="errore" tono="text-errore">Not completed</Segno>
          <span className="piccolo block text-tenue">{motivoTurno(passo.motivo ?? null)}</span>
        </span>
      )
    case 'bloccato': return <span className="text-tenue">Not run</span>
    case 'inutile': return <span className="text-tenue">Not needed</span>
    default: return <span className="text-tenue">To do</span>
  }
}

function passiDi(p: PersonaInLista): [string, Passo][] {
  const conclusa = p.stato !== 'in_lista'
  const cerca = (prova: (t: Turno) => boolean) => p.turni.filter(prova)
  const uno = (agente: string, giro: string, pronto: boolean): Passo => {
    const t = cerca((x) => x.agente === agente && x.giro === giro)[0]
    if (t) return t.stato === 'svolto' ? { stato: 'fatto' } : { stato: 'saltato', motivo: t.motivo }
    return conclusa ? senza : { stato: pronto ? 'ora' : 'attesa' }
  }
  const iniziata = p.turni.length > 0
  // Dopo un passo non svolto gli altri non partono: non è che "non servivano".
  const senza = { stato: p.turni.some((t) => t.stato === 'non_svolto') ? 'bloccato' : 'inutile' } as const
  const competenza = uno('competenza', '1', iniziata)
  const percorso = uno('percorso', '1', iniziata)
  const scettico = uno('scettico', '1', competenza.stato === 'fatto' && percorso.stato === 'fatto')

  const scambio = (n: 1 | 2): Passo => {
    const risposte = cerca((t) => t.giro === `dopo-${n}`)
    const saltato = risposte.find((t) => t.stato === 'non_svolto')
      ?? cerca((t) => t.agente === 'scettico' && t.giro === `${n + 1}` && t.stato === 'non_svolto')[0]
    if (saltato) return { stato: 'saltato', motivo: saltato.motivo }
    if (cerca((t) => t.agente === 'scettico' && t.giro === `${n + 1}`).length) return { stato: 'fatto' }
    if (conclusa) return risposte.length ? { stato: 'fatto' } : senza
    // Lo scettico ha finito il giro prima: o c'è uno scambio in corso, o si sta chiudendo.
    return { stato: cerca((t) => t.agente === 'scettico' && t.giro === `${n}`).length ? 'ora' : 'attesa' }
  }
  return [
    ['Competence', competenza], ['Career', percorso], ['Skeptic', scettico],
    ['Exchange 1', scambio(1)], ['Exchange 2', scambio(2)],
  ]
}
