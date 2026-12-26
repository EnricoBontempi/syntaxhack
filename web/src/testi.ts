import type {
  Decisione, EsitoRicerca, Fonte, Giudizio, ParereUmano, StatoFonte, StatoRicerca, ValoreEsito, ValoreParere,
} from './tipi'

/** Parole dell'interfaccia, sempre in inglese. I contenuti restano nella lingua della job
 *  description; le parole del dossier sono le stesse di app/esporta.py. */
export const T = {
  codice: 'en',
  dossier: 'Dossier', creato: 'Created on', panoramica: 'Overview',
  requisiti: 'Confirmed requirements', requisito: 'Requirement', tipo: 'Type', esito: 'Outcome',
  indispensabile: 'Essential', secondario: 'Secondary', non_verificabile: 'Not verifiable',
  lingua: 'en' as string, limiti: 'Limits', confronto: 'Comparison', persona: 'Person', persone: 'People',
  posto: 'Rank', pari: 'tied', fase: 'Career stage', chi: 'Who they are', perche: 'Why them',
  scettico: 'Skeptic', ingresso: 'Entry', dubbi: "Skeptic's doubts",
  nessun_dubbio: 'No objections.', unione: 'Profile match', mobilita: 'Mobility signals',
  citare: 'Work to mention', prove: 'Evidence', letta: 'Read on', risposta: 'Answer',

  fonti: { paper: 'Papers', tesi: 'Theses' } as Record<Fonte, string>,
  fonte: { paper: 'Paper', tesi: 'Thesis' } as Record<Fonte, string>,
  esiti: {
    dimostrato: 'Demonstrated', parziale: 'Partial', non_trovato: 'Not found',
  } as Record<ValoreEsito, string>,
  stati: {
    trovato: 'Found', non_trovato: 'Not found', errore: 'Source error', non_cercato: 'Not searched',
  } as Record<StatoFonte, string>,
  pareri: {
    confermo: 'Confirmed', contesto: 'Contested', non_posso_stabilirlo: 'Cannot establish',
  } as Record<ValoreParere, string>,
  non_richiesto: 'Not reviewed', aperto: 'Open', risolto: 'Settled',
  azioni: { ritira: 'Withdrawn', corregge: 'Corrected', difende: 'Defended' },
  oggetti: {
    identita: 'Identity', esito: 'Outcome', ruolo: 'Role', fase: 'Career stage',
    mobilita: 'Mobility signals', perche_lei: 'Why them', da_citare: 'Work to mention',
  } as Record<string, string>,
  come_finito: 'How it ended', dubbio: 'Doubt',
  resta_aperto: 'The doubt stays open.', piu_prudente: 'The more cautious outcome applies.',
  nuove_prove: 'New evidence the skeptic asked for',
  identita: "Skeptic's opinion on identity",
  avviso_titolo: 'Probable match: check before making contact',
  avviso_testo: 'These works were linked by a compatible name and the clues below. No identifier confirms that they belong to one person.',
  indizi: 'Clues',
  giudizi: {
    adatte: 'Papers and theses suit this role.',
    in_parte: 'Papers and theses suit this role only in part.',
    poco_adatte: 'Papers and theses are a poor fit for this role.',
    sconosciuto: 'It was not possible to estimate how well the sources suit this role.',
  } as Record<Giudizio, string>,
  archivi: 'Archives consulted', guasti: 'did not respond',
  numeri: {
    persone_trovate: 'people found', lavori_letti: 'works read', in_lista: 'shortlisted',
    esaminate: 'fully examined', nel_dossier: 'in this dossier',
  },
  lavori: (n: number) => (n === 1 ? '1 work' : `${n} works`),
  senza_prove: 'no useful evidence',
  dubbi_aperti: (n: number) => (n === 1 ? '1 open doubt' : `${n} open doubts`), probabile: 'Probable match',
  regola: 'Order: most essential requirements demonstrated, then most partial, then fewest open doubts. When all three are equal, people share the same rank.',
  a_pari: 'People with the same rank are tied; among them, those with more first-author evidence are listed first.',
  da_stabilire: (n: number) => (n === 1 ? 'One point could not be established either way.' : `${n} points could not be established either way.`),
  parziale_titolo: 'Partial dossier',
  parziale: 'The search did not run to the end. The dossier holds only what was completed before then.',
  vuoto_titolo: 'Nobody is in this dossier',
  vuoto: 'Nobody met the threshold: at least half of the verifiable essential requirements demonstrated, and no open doubt about identity. The threshold is never lowered to fill the dossier. The limits explain what was missing.',
  motivi: 'Reasons, with the number of people', guarda_fuori: 'See who was left out, and why',
  scorri: 'Scroll sideways to see every requirement.',
  scarica: 'Download Markdown', stampa: 'Print', fuori: 'People left out', fuori_breve: 'Left out',
  vai_a: 'Go to', precedente: 'Previous', successiva: 'Next',
  copia: 'Copy citation', copiata: 'Copied', copia_no: 'Select the line to copy it',
  apri_prova: 'Open evidence', chiudi: 'Close', apri_fonte: 'Open the source',
  estratto: 'Extract, in the original language', altri_estratti: 'Other extracts from this work',
  data_fonte: 'Date of source', posizione: 'Author position', da_dove: 'Taken from',
  posizioni: { primo: 'First author', corrispondente: 'Corresponding author', altro: 'Co-author' },
  autore_tesi: 'Author of the thesis', in_corso: 'thesis in progress',
  campi: {
    riassunto: 'Abstract', testo_completo: 'Full text', affiliazione: 'Author affiliation',
    finanziamento: 'Funding statement', dati_tesi: 'Thesis record',
  },
  link: {
    controllo: 'Checking the link…', attivo: 'The link works.',
    non_attivo: 'This link no longer works. The extract and the dates remain as they were read.',
    da_verificare: 'The link could not be checked automatically. Open it to see.',
  },
  fuori_testo: 'People the search found but left out, each with the reason. Shortlisted people who were never examined are counted in the limits of the dossier.',
  fuori_esaminate: 'Examined, but not included', fuori_escluse: 'Left out before the examination',
  fuori_vuoto: 'Nobody was left out.', torna: 'Back to the dossier', ente: 'Institution',
  ultimo: 'Latest work', motivo: 'Reason', cerca_nome: 'Filter by name or institution',
  fuori_nessuno: 'No name or institution matches.',
  mostrati: (n: number, m: number) => `Showing ${n} of ${m}.`,
  mostra_prove: (n: number) => (n === 1 ? 'Show all evidence (1 work)' : `Show all evidence (${n} works)`),
  nascondi_prove: 'Hide the evidence',
  esiti_titolo: 'Requirements and evidence',
  spesa: 'Cost of this search', stimata: 'estimated',
  ignota: (x: string) => `plus an unknown cost of up to ${x}`,
}

/** Perché un passo non è stato svolto, in inglese semplice. */
const MOTIVI: Record<string, string> = {
  tetto_agente: 'the budget for this step was used up',
  tetto_persona: 'the budget for this person was used up',
  tetto_ricerca: 'the spending cap of this search was reached',
  tetto_giorno: "today's spending cap was reached",
  fermata: 'the search was stopped',
  non_valida: 'the model gave an answer we could not use, twice',
  rifiuto: 'the model declined to answer',
  errore: 'a technical error',
  interrotto: 'the step was interrupted',
}
export const motivoTurno = (codice: string | null) => MOTIVI[codice ?? ''] ?? MOTIVI.errore!

/** Perché un risultato è parziale (app/dossier.py, `_parziale`). */
export const PARZIALE: Record<string, string> = {
  fermata: 'You stopped the search before it was done.',
  tetto_ricerca: 'The spending cap of this search was reached.',
  tetto_giorno: "Today's spending cap was reached.",
  fonte_paper: 'Paper archives did not answer, so papers are missing.',
  fonte_tesi: 'Thesis archives did not answer, so theses are missing.',
  esami: 'Some examinations could not be completed.',
}

export const ESITI_RICERCA: Record<EsitoRicerca, string> = {
  completa: 'Completed', parziale: 'Partial', fallita: 'Failed', annullata: 'Cancelled',
  non_avviata: 'Not started', senza_fonti: 'No source answered',
}
export const STATI_APERTI: Partial<Record<StatoRicerca, string>> = {
  requisiti: 'Reading', da_confermare: 'Needs your review', in_corso: 'Running',
}

export const DECISIONI: Record<Exclude<Decisione, ''>, string> = {
  contattare: 'Worth contacting', da_valutare: 'Needs a closer look', non_adatto: 'Not a match for this role',
}
export const PARERI_UMANI: Record<Exclude<ParereUmano, ''>, string> = {
  concordo: 'Agree', dubbio: 'Unsure', non_concordo: 'Disagree',
}
export const TEMI: Record<string, string> = {
  eta: 'age', salute: 'health', origine: 'origin', famiglia: 'family life', opinioni: 'opinions or faith',
}
