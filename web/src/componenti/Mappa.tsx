import { AGENTI, STATI_AGENTE } from '../agenti'
import { durata, millesimi, plurale } from '../formato'
import type { Agente, Messaggio, Quadro, Ricerca, StatoAgente, VoceAgente } from '../tipi'
import { Icona, type Forma } from './Segni'

/** Dove sta ogni agente: centro del nodo, in centesimi della mappa. */
const POSTI: Record<Agente, [number, number]> = {
  requisiti: [8, 50], fonte_paper: [25.5, 20], fonte_tesi: [25.5, 80], unione: [42, 50],
  scrematura: [57.5, 50], competenza: [74.5, 14], scettico: [74.5, 50], percorso: [74.5, 86],
  redazione: [92, 50],
}
/** Chi passa il lavoro a chi. Lo decide il motore, sempre nello stesso ordine. */
const PASSAGGI: [Agente, Agente][] = [
  ['requisiti', 'fonte_paper'], ['requisiti', 'fonte_tesi'], ['fonte_paper', 'unione'], ['fonte_tesi', 'unione'],
  ['unione', 'scrematura'], ['scrematura', 'competenza'], ['scrematura', 'percorso'], ['scettico', 'redazione'],
]
const COLLOQUI: Agente[] = ['competenza', 'percorso']
const LARGO = 6.6 // mezza larghezza di un nodo, in centesimi

const SEGNI: Record<StatoAgente, [Forma, string]> = {
  attivo: ['attesa', 'text-vivo'], in_coda: ['punti', 'text-vivo'], non_partito: ['vuoto', 'text-tenue'],
  in_pausa: ['pieno', 'text-fonte'], concluso: ['pieno', 'text-fonte'],
}

/** Un agente che ha finito senza riuscirci non può sembrare riuscito. Vuoto se è andata bene. */
export function mancato(a: VoceAgente, r: Ricerca): string {
  if (a.stato !== 'concluso' && a.stato !== 'in_pausa') return ''
  const fonte = a.id === 'fonte_paper' ? 'paper' : a.id === 'fonte_tesi' ? 'tesi' : ''
  const stati = r.stati.filter((x) => x.fonte === fonte && x.stato !== 'non_cercato')
  if (stati.length && stati.every((x) => x.stato === 'errore')) return 'Archives did not answer'
  return a.svolti === 0 && r.esito !== null ? 'Not completed' : ''
}
export const segno = (a: VoceAgente, r: Ricerca): [Forma, string] => (mancato(a, r) ? ['errore', 'text-errore'] : SEGNI[a.stato])

interface Proprieta { quadro: Quadro; r: Ricerca; apri: (a: Agente) => void; adesso: number }

/** Gli agenti e i loro passaggi. Ogni stato e ogni numero viene dagli eventi registrati. */
export function Mappa({ quadro, r, apri, adesso }: Proprieta) {
  const per = Object.fromEntries(quadro.agenti.map((a) => [a.id, a])) as Record<Agente, VoceAgente>
  return (
    <>
      <div className="relative hidden h-[25rem] lg:block" role="group" aria-label="Agents">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 size-full" aria-hidden="true">
          {PASSAGGI.map(([da, a]) => (
            <path key={da + a} className="legame" d={curva(da, a)} data-stato={statoLegame(per[da], per[a])} />
          ))}
          {COLLOQUI.map((a) => {
            const [x, y] = POSTI[a]
            const quanti = scambi(quadro.messaggi, a)
            const aperti = per[a].attive.some((l) => l.giro.startsWith('dopo'))
            return <path key={a} className="legame" d={`M ${x} ${y} L ${x} 50`} data-stato={aperti ? 'vivo' : quanti ? 'scambio' : ''} />
          })}
        </svg>
        {COLLOQUI.map((a) => {
          const quanti = scambi(quadro.messaggi, a)
          return quanti > 0 && (
            <span key={a} className="dato absolute rounded bg-piano px-1.5 text-avviso" style={{ left: `${POSTI[a][0]}%`, top: `${(POSTI[a][1] + 50) / 2}%`, transform: 'translate(-50%, -50%)' }}>
              {plurale(quanti, 'objection', 'objections')}
            </span>
          )
        })}
        {quadro.agenti.map((a) => (
          <div key={a.id} className="absolute" style={{ left: `${POSTI[a.id][0] - LARGO}%`, top: `${POSTI[a.id][1]}%`, width: `${LARGO * 2}%`, transform: 'translateY(-50%)' }}>
            <Nodo a={a} r={r} apri={apri} adesso={adesso} />
          </div>
        ))}
      </div>
      <ol className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:hidden" aria-label="Agents">
        {quadro.agenti.map((a) => <li key={a.id}><Nodo a={a} r={r} apri={apri} adesso={adesso} /></li>)}
      </ol>
    </>
  )
}

function Nodo({ a, r, apri, adesso }: { a: VoceAgente; r: Ricerca; apri: (a: Agente) => void; adesso: number }) {
  const [forma, tono] = segno(a, r)
  return (
    <button type="button" className="nodo" data-stato={a.stato} data-agente={a.id} aria-haspopup="dialog" onClick={() => apri(a.id)}>
      <span className="flex items-center gap-1.5">
        <Icona forma={forma} className={tono} />
        <span className="nodo-nome font-semibold">{AGENTI[a.id].nome}</span>
      </span>
      <span className="piccolo mt-0.5 block text-tenue">{mancato(a, r) || detto(a, adesso)}</span>
    </button>
  )
}

function detto(a: VoceAgente, adesso: number): string {
  if (a.stato === 'attivo' || a.stato === 'in_coda') {
    const primo = a.attive.map((x) => x.da).sort()[0]!
    const quanti = a.attive.length > 1 ? `${a.attive.length} at once, ` : ''
    const riprova = a.attive.some((x) => x.stato === 'in_riprova') ? 'retrying, ' : ''
    return a.stato === 'in_coda' ? 'Waiting for a slot' : `${riprova}${quanti}${durata(primo, adesso)}`.replace(/^./, (c) => c.toUpperCase())
  }
  if (a.stato === 'non_partito') return STATI_AGENTE.non_partito
  const fatti = plurale(a.svolti, 'task', 'tasks')
  return `${fatti} done${a.non_svolti ? `, ${a.non_svolti} failed` : ''}`
}

const scambi = (m: Messaggio[], a: Agente) => m.filter((x) => x.tipo === 'obiezione' && x.a === a).length

function curva(da: Agente, a: Agente): string {
  const [x1, y1] = [POSTI[da][0] + LARGO, POSTI[da][1]]
  const [x2, y2] = [POSTI[a][0] - LARGO, POSTI[a][1]]
  const m = (x1 + x2) / 2
  return `M ${x1} ${y1} C ${m} ${y1} ${m} ${y2} ${x2} ${y2}`
}

function statoLegame(da: VoceAgente, a: VoceAgente): string {
  if (a.stato === 'attivo' || a.stato === 'in_coda') return 'vivo'
  return a.stato !== 'non_partito' && da.stato !== 'non_partito' ? 'passato' : ''
}

export const tempoMedio = (a: VoceAgente) => (a.ms_medio === null ? 'Not measured' : millesimi(a.ms_medio))
