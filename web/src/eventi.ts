import { ARCHIVI, lavoro, nomeAgente } from './agenti'
import { millesimi, plurale } from './formato'
import { motivoTurno, T } from './testi'
import type { Agente, Evento, Fonte, Ricerca, StatoFonte } from './tipi'

/** I passi del motore, come si chiamano per chi guarda. */
export const PASSI_MOTORE: Record<string, string> = {
  requisiti: 'Reading the job description', da_confermare: 'Requirements ready for your review', fonti: 'Searching the sources', unione: 'Matching profiles',
  lettura: 'Reading abstracts', scrematura: 'Building the shortlist', esame: 'Examining people',
  redazione: 'Writing the dossier', finita: 'Dossier ready', senza_fonti: 'No source answered',
  annullata: 'Search cancelled', guasta: 'Search interrupted by a fault', non_partita: 'Search not started',
}

/** Confermata ma senza un posto libero: il motore ne porta avanti due per volta. */
export const inFila = (r: { stato: string; passo: string }) =>
  r.stato === 'in_corso' && (r.passo === 'requisiti' || r.passo === 'da_confermare')

export type Peso = 'chiave' | 'dettaglio' | 'problema'
export interface Riga {
  id: number
  quando: string
  chi: string
  testo: string
  peso: Peso
  persona: string | null
}

/** Un evento registrato, detto in parole. Vuoto se non dice nulla a chi guarda. */
export function racconta(e: Evento, r: Ricerca): Riga | null {
  const persona = typeof e.persona === 'string' ? e.persona : null
  const nome = r.persone.find((p) => p.id === persona)?.nome
  const su = nome ? `${nome}: ` : ''
  const riga = (chi: string, testo: string, peso: Peso): Riga =>
    ({ id: e.id, quando: e.quando, chi, testo, peso, persona })
  const agente = e.agente as Agente
  const giro = String(e.giro ?? '')
  const fonte = e.fonte as Fonte
  switch (e.tipo) {
    case 'passo': {
      const guasto = e.passo === 'guasta' || e.passo === 'senza_fonti'
      return riga('Engine', PASSI_MOTORE[String(e.passo)] ?? String(e.passo), guasto ? 'problema' : 'chiave')
    }
    case 'inizio': return riga(nomeAgente(agente), `${su}${minuscola(lavoro(agente, giro), !!nome)}`, 'dettaglio')
    case 'fine':
      return e.stato === 'errore'
        ? riga(nomeAgente(agente), `${su}step failed (${String(e.motivo)})`, 'problema')
        : riga(nomeAgente(agente), `${su}${minuscola(lavoro(agente, giro), !!nome)}, done${tempo(e.ms)}`, 'dettaglio')
    case 'turno':
      return e.svolto
        ? riga(nomeAgente(agente), `${su}${minuscola(lavoro(agente, giro), !!nome)}, done${tempo(e.ms)}`, nome && !giro.startsWith('lettura') ? 'chiave' : 'dettaglio')
        : riga(nomeAgente(agente), `${su}not completed, ${motivoTurno(e.motivo as string)}`, 'problema')
    case 'riprova': return riprova(e, riga)
    case 'consulta': return consulta(e, riga)
    case 'fonte': {
      const requisito = r.requisiti.find((q) => q.id === e.requisito)?.testo
      const stato = e.stato as StatoFonte
      return requisito
        ? riga(T.fonti[fonte], `“${requisito}”: ${stato === 'trovato' ? T.lavori(Number(e.lavori)) : T.stati[stato].toLowerCase()}`,
          stato === 'errore' ? 'problema' : 'chiave')
        : null
    }
    case 'unione': return riga('Matching', `${plurale(Number(e.persone), 'person', 'people')} after matching profiles`, 'chiave')
    case 'lettura':
      return riga(T.fonti[fonte], `${plurale(Number(e.lavori), 'abstract', 'abstracts')} read, ${plurale(Number(e.estratti), 'useful extract', 'useful extracts')}`, 'chiave')
    case 'lista': return riga('Shortlist', `${plurale(Number(e.persone), 'person', 'people')} on the shortlist`, 'chiave')
    case 'secondo_gruppo': return riga('Engine', 'Fewer than 5 people qualify: examining the next group', 'chiave')
    case 'persona': return nome ? riga('Engine', `${nome} ${e.valida ? 'enters the dossier' : 'does not enter the dossier'}`, 'chiave') : null
    case 'richiesta':
      return nome ? riga('Skeptic', `${nome}: asked ${T.fonti[fonte]} for new evidence, ${T.stati[e.stato as StatoFonte].toLowerCase()}`, 'chiave') : null
    case 'fermata': return riga('You', 'Stop requested', 'chiave')
    case 'ripresa': return riga('Engine', 'Resumed after an interruption, from the last completed step', 'chiave')
    default: return null
  }
}

type Fai = (chi: string, testo: string, peso: Peso) => Riga
const minuscola = (x: string, si: boolean) => (si ? x.charAt(0).toLowerCase() + x.slice(1) : x)
const tempo = (ms: unknown) => (typeof ms === 'number' ? ` in ${millesimi(ms)}` : '')

export const motivoArchivio = (m: string) => {
  if (m.startsWith('HTTP ')) return `answered with error ${m.slice(5)}`
  if (m.startsWith('quota')) return 'daily quota used up'
  if (m === 'risposta illeggibile') return 'sent an unreadable answer'
  if (/timeout|tempo/i.test(m)) return 'took too long to answer'
  if (m.startsWith('tetto')) return 'spending cap reached'
  if (m === 'fermata') return 'search stopped'
  return 'could not be reached'
}

function riprova(e: Evento, riga: Fai): Riga {
  const attesa = Number(e.attesa) > 0 ? `, retrying in ${Number(e.attesa).toFixed(0)} s` : ', retrying'
  if (e.archivio) {
    return riga(ARCHIVI[String(e.archivio)] ?? String(e.archivio), `${motivoArchivio(String(e.motivo))}${attesa}`, 'problema')
  }
  return riga(nomeAgente(e.agente), e.motivo === 'non_valida'
    ? 'answer rejected by the checks, asking again' : `model service busy${attesa}`, 'problema')
}

function consulta(e: Evento, riga: Fai): Riga {
  const chi = ARCHIVI[String(e.archivio)] ?? String(e.archivio)
  if (e.stato === 'errore') return riga(chi, motivoArchivio(String(e.motivo)), 'problema')
  if (e.stato === 'non_cercato') return riga(chi, `not searched, ${motivoArchivio(String(e.motivo))}`, 'problema')
  const quanti = typeof e.risultati === 'number' ? plurale(e.risultati, 'record', 'records') : 'answered'
  return riga(chi, `${quanti}${e.cache ? ', from the local copy' : tempo(e.ms)}, for ${nomeAgente(e.agente)}`, 'dettaglio')
}
