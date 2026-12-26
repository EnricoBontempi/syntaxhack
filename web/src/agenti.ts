import type { Agente, StatoAgente } from './tipi'

/** Chi lavora nel motore, con parole per chi guarda. L'unione è codice: nessun modello. */
export const AGENTI: Record<Agente, { nome: string; ruolo: string; legge: string; scrive: string }> = {
  requisiti: {
    nome: 'Requirements', ruolo: 'Turns the job description into requirements you can check.',
    legge: 'The job description', scrive: 'Requirements and search terms, for you to confirm',
  },
  fonte_paper: {
    nome: 'Papers', ruolo: 'Searches paper archives, then reads the abstracts it finds.',
    legge: 'OpenAlex', scrive: 'Works, authors and exact sentences',
  },
  fonte_tesi: {
    nome: 'Theses', ruolo: 'Searches thesis archives, then reads the abstracts it finds.',
    legge: 'OpenAlex, HAL, theses.fr', scrive: 'Theses, authors and exact sentences',
  },
  unione: {
    nome: 'Matching', ruolo: 'Decides which profiles belong to the same person. Fixed rules, no model.',
    legge: 'Authors from papers and theses', scrive: 'One profile per person, with the reason for each match',
  },
  scrematura: {
    nome: 'Shortlist', ruolo: 'Orders people by how closely their work fits the requirements.',
    legge: 'Extracts, without names', scrive: 'Who gets examined, and in which order',
  },
  competenza: {
    nome: 'Competence', ruolo: 'Checks every requirement against what the person has published.',
    legge: 'Works and extracts of one person', scrive: 'An outcome per requirement, with quotes',
  },
  percorso: {
    nome: 'Career', ruolo: 'Reconstructs role and career stage from public works.',
    legge: 'Dated works and affiliations', scrive: 'Role, career stage, mobility signals',
  },
  scettico: {
    nome: 'Skeptic', ruolo: 'Challenges outcomes and identity, and asks for more evidence.',
    legge: 'What Competence and Career concluded', scrive: 'Objections, evidence requests, opinions',
  },
  redazione: {
    nome: 'Writing', ruolo: 'Writes the short summary, only from evidence already accepted.',
    legge: 'Accepted evidence', scrive: 'Why this person, and a work to mention',
  },
}

export const STATI_AGENTE: Record<StatoAgente, string> = {
  attivo: 'Working', in_coda: 'Waiting for a slot', non_partito: 'Not started', in_pausa: 'Idle', concluso: 'Done',
}

export const ARCHIVI: Record<string, string> = {
  openalex: 'OpenAlex', hal: 'HAL', theses_fr: 'theses.fr', arxiv: 'arXiv',
}

export const nomeAgente = (id: unknown) => AGENTI[id as Agente]?.nome ?? String(id)

/** Che lavoro è un giro, in parole. */
export function lavoro(agente: Agente, giro: string): string {
  if (agente === 'requisiti') return 'Reading the job description'
  if (giro.startsWith('prove-')) return 'Looking for evidence the Skeptic asked for'
  if (agente === 'fonte_paper' || agente === 'fonte_tesi') {
    return giro === 'ricerca' ? 'Searching the archives' : 'Reading abstracts'
  }
  if (agente === 'unione') return 'Matching profiles'
  if (agente === 'scrematura') return 'Ordering the shortlist'
  if (agente === 'redazione') return 'Writing the summary'
  if (agente === 'scettico') return giro === '1' ? 'First review' : `Reviewing the answers, round ${Number(giro) - 1}`
  if (giro.startsWith('dopo')) return 'Answering the Skeptic'
  return agente === 'competenza' ? 'Checking requirements' : 'Reconstructing the career'
}
