import { plurale } from './formato'
import { motivoTurno, testiDi } from './testi'
import type { Evento, Fonte, Ricerca, StatoFonte } from './tipi'

const T = testiDi('en')
const AGENTE: Record<string, string> = {
  competenza: 'competence', percorso: 'career', scettico: 'the skeptic check', redazione: 'writing',
}
const FATTO: Record<string, string> = {
  competenza: 'competence examined', percorso: 'career examined',
  scettico: 'checked by the skeptic', redazione: 'summary written',
}

/** Un evento in parole semplici. Vuoto se non dice nulla a chi guarda. */
export function raccontoEvento(e: Evento, r: Ricerca): string {
  const fonte = e.fonte as Fonte
  const nome = r.persone.find((p) => p.id === e.persona)?.nome
  const requisito = r.requisiti.find((q) => q.id === e.requisito)?.testo
  switch (e.tipo) {
    case 'fonte':
      return requisito ? `${T.fonti[fonte]}, “${requisito}”: ${dettoStato(e.stato as StatoFonte, Number(e.lavori))}` : ''
    case 'unione': return `${plurale(Number(e.persone), 'person', 'people')} found after matching profiles`
    case 'lettura':
      return `${T.fonti[fonte]}: ${plurale(Number(e.lavori), 'abstract', 'abstracts')} read, ${plurale(Number(e.estratti), 'useful extract', 'useful extracts')}`
    case 'lista': return `Shortlist ready: ${plurale(Number(e.persone), 'person', 'people')}`
    case 'secondo_gruppo': return 'Fewer than 5 people qualify: examining the next 10'
    case 'persona': return nome ? `${nome}: examined, ${e.valida ? 'enters the dossier' : 'does not enter the dossier'}` : ''
    case 'richiesta':
      return nome ? `${nome}: the skeptic asked ${T.fonti[fonte].toLowerCase()} for new evidence, ${T.stati[e.stato as StatoFonte].toLowerCase()}` : ''
    case 'turno': return turno(e, nome)
    case 'fermata': return 'Stop requested'
    case 'ripresa': return 'Resumed after an interruption'
    default: return ''
  }
}

const dettoStato = (stato: StatoFonte, lavori: number) =>
  stato === 'trovato' ? T.lavori(lavori) : T.stati[stato].toLowerCase()

function turno(e: Evento, nome: string | undefined): string {
  const passo = AGENTE[String(e.agente)]
  if (!e.svolto) return `${nome ? `${nome}: ` : ''}${passo ?? 'a step'} not completed, ${motivoTurno(e.motivo as string)}`
  if (!nome || !passo) return ''
  return String(e.giro).startsWith('dopo') ? `${nome}: ${passo} answered the skeptic`
    : `${nome}: ${FATTO[String(e.agente)]}`
}
