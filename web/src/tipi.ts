/** Le forme dell'API, scritte a mano da app/api, app/modelli.py e app/dossier.py. */

export type Ruolo = 'demo' | 'team'
export type Modo = 'demo' | 'completa'
export type Lingua = 'it' | 'en'
export type Fonte = 'paper' | 'tesi'
export const FONTI: Fonte[] = ['paper', 'tesi']
export type StatoFonte = 'trovato' | 'non_trovato' | 'errore' | 'non_cercato'
export type ValoreEsito = 'dimostrato' | 'parziale' | 'non_trovato'
export type TipoRequisito = 'indispensabile' | 'secondario'
export type ValoreParere = 'confermo' | 'contesto' | 'non_posso_stabilirlo'
export type Giudizio = 'adatte' | 'in_parte' | 'poco_adatte' | 'sconosciuto'

export type StatoRicerca =
  | 'requisiti' | 'da_confermare' | 'in_corso' | 'finita'
  | 'non_partita' | 'senza_fonti' | 'annullata' | 'guasta'

/** Come è finita una ricerca. Vuoto se è ancora aperta. */
export type EsitoRicerca =
  | 'completa' | 'parziale' | 'fallita' | 'annullata' | 'non_avviata' | 'senza_fonti'

export interface VoceElenco {
  id: string
  titolo: string
  creata: string
  stato: StatoRicerca
  modo: Modo
  pronta: boolean
  nota: string
  persone: number | null
  esaminate: number | null
  trovate: number | null
  finto: boolean
  passo: string
  finita: string | null
  confermata: string | null
  fermata: boolean
  esito: EsitoRicerca | null
  valutate: number
}

export interface Elenco {
  ricerche: VoceElenco[]
  ruolo: Ruolo
  finto: boolean
}

export interface Requisito {
  id: string
  ordine: number
  testo: string
  citazione: string
  tipo: TipoRequisito
  verificabile: boolean
  perche_no: string
  termini: string[]
  contesto: string[]
  rifiutato: boolean
  motivo_rifiuto: string
}

export interface RequisitoScelto {
  id: string
  testo: string
  tipo: TipoRequisito
  termini: string[]
}

export interface GiudizioFonti {
  giudizio: Giudizio
  conteggi: Record<string, Record<Fonte, number | null>>
  soglia: number
}

export interface StatoRequisito {
  requisito_id: string
  fonte: Fonte
  stato: StatoFonte
  motivo: string
  lavori: number
}

export interface Turno {
  agente: string
  giro: string
  stato: 'svolto' | 'non_svolto'
  motivo: string | null
  inizio: string
  fine: string
}

export interface PersonaInLista {
  id: string
  nome: string
  stato: 'in_lista' | 'valida' | 'non_valida'
  motivo: string
  ordine: number | null
  ente: string
  turni: Turno[]
}

export interface Spesa {
  speso_usd: number
  per_agente: Record<string, number>
  stimato: boolean
  in_corso_usd: number
  sconosciute: number
  sconosciute_massimo_usd: number
  tetto_usd: number | null
}

export interface Lettura {
  lavori: number
  estratti: number
  scartati: number
}

export interface Ricerca {
  id: string
  titolo: string
  testo: string
  stato: StatoRicerca
  modo: Modo
  lingua: string | null
  creata: string
  confermata: string | null
  finita: string | null
  fermata: boolean
  passo: string
  motivo_stop: string
  cosa_manca: string
  requisiti: Requisito[]
  giudizio: GiudizioFonti | null
  stati: StatoRequisito[]
  archivi_guasti: string[]
  unione: {
    persone: number
    certe: number
    probabili: number
    segnalate: number
    da_leggere: number
  } | null
  letture: Record<Fonte, Lettura | null>
  persone: PersonaInLista[]
  turni: Turno[]
  spesa: Spesa
  per_gruppo: number
  ultimo_evento: number
  finto: boolean
  esito: EsitoRicerca | null
  parziale: string[]
  servizi_assenti: boolean
  modo_fonti: string
}

export interface Evento {
  id: number
  tipo: string
  quando: string
  [campo: string]: unknown
}

export interface Voce {
  testo: string
  valore: string
  stato: 'attiva' | 'corretta' | 'ritirata'
  prove: string[]
}

export interface Prova {
  id: string
  etichetta: string
  tipo: Fonte
  titolo: string
  in_corso: boolean
  estratto: string
  campo: 'riassunto' | 'testo_completo' | 'affiliazione' | 'finanziamento' | 'dati_tesi'
  url: string
  data_fonte: string
  data_lettura: string
  posizione: 'primo' | 'corrispondente' | 'altro'
}

export interface RigaRequisito {
  requisito_id: string
  testo: string
  tipo: TipoRequisito
  esito: ValoreEsito | null
  motivo_mancante: string
  motivo: string
  abbassato: boolean
  nota: string
  prove: string[]
  fonti: Record<Fonte, StatoFonte>
  scettico: { valore: ValoreParere; motivo: string } | null
}

export interface Dubbio {
  oggetto: string
  requisito: string
  motivo: string
  stato: 'aperta' | 'risolta'
  chiusura: string
  risposta: { azione: 'ritira' | 'corregge' | 'difende'; testo: string; prove: string[] } | null
  senza_risposta: string
}

export interface Scheda {
  id: string
  nome: string
  posto: number
  pari: boolean
  orcid: string
  enti: { id: string; nome: string; paese?: string; dal: string; al: string }[]
  ruolo: Voce | null
  fase: Voce | null
  perche_lei: Voce[]
  requisiti: RigaRequisito[]
  ingresso: string
  identita: { valore: ValoreParere; motivo: string } | null
  dubbi: Dubbio[]
  richieste: { fonte: Fonte; cosa: string; stato: StatoFonte; requisito_id: string }[]
  unione: {
    esito: 'certa' | 'probabile' | 'nessuna'
    testo: string
    indizi: string[]
    note: string[]
  }
  mobilita: Voce[]
  nessuna_mobilita: string
  da_citare: (Voce & { titolo: string; data: string; url: string }) | null
  prove: Prova[]
}

export interface Dossier {
  ricerca_id: string
  creato: string
  lingua: string
  titolo: string
  modo: Modo
  requisiti: Pick<Requisito, 'id' | 'testo' | 'tipo' | 'verificabile' | 'perche_no'>[]
  fonti: {
    stati: Record<string, Partial<Record<Fonte, { stato: StatoFonte; motivo: string; lavori: number }>>>
    archivi: Record<Fonte, string[]>
    guasti: string[]
    giudizio: Giudizio
  }
  limiti: string[]
  numeri: {
    persone_trovate: number
    lavori_letti: number
    in_lista: number
    esaminate: number
    valide: number
  }
  persone: Scheda[]
  escluse_dopo_esame: { motivo: string; persone: number }[]
  spesa: Spesa
  parziale?: string[]
}

export interface Fuori {
  id: string
  nome: string
  stato: 'esclusa' | 'non_valida'
  motivo: string
  ente: string
  ultimo: string
}

export type StatoLink = 'attivo' | 'non_attivo' | 'da_verificare'

// --- attività dal vivo (app/osserva.py) ---

export type Agente =
  | 'requisiti' | 'fonte_paper' | 'fonte_tesi' | 'unione' | 'scrematura'
  | 'competenza' | 'percorso' | 'scettico' | 'redazione'
export type StatoAgente = 'attivo' | 'in_coda' | 'non_partito' | 'in_pausa' | 'concluso'

export interface LavoroInCorso {
  giro: string
  persona: string | null
  da: string
  stato: 'attivo' | 'in_coda' | 'in_riprova'
  riprove: number
}

export interface VoceAgente {
  id: Agente
  stato: StatoAgente
  attive: LavoroInCorso[]
  svolti: number
  non_svolti: number
  riprove: number
  ms_medio: number | null
  ultimo: string | null
  speso_usd: number | null
  modello: string | null
}

export interface Archivio {
  id: string
  riuscite: number
  fallite: number
  non_partite: number
  da_cache: number
  schede: number
  riprove: number
  ms_medio: number | null
  ultimo: string
  ultimo_errore: string
}

export interface Messaggio {
  id: string
  tipo: 'obiezione' | 'richiesta'
  persona: string
  nome: string
  scambio: number
  da: Agente
  a: Agente
  oggetto: string
  requisito: string
  testo: string
  quando: string | null
  stato: string
  esito_proposto?: ValoreEsito | null
  risposta?: {
    azione: 'ritira' | 'corregge' | 'difende'
    testo: string
    prove: number
    quando: string | null
  } | null
  chiusura?: string
  motivo?: string | null
  prove?: number
}

export interface Quadro {
  agenti: VoceAgente[]
  archivi: Archivio[]
  messaggi: Messaggio[]
}

// --- giudizi di chi legge (app/valutazioni.py) ---

export type Decisione = '' | 'contattare' | 'da_valutare' | 'non_adatto'
export type ParereUmano = '' | 'concordo' | 'dubbio' | 'non_concordo'

export interface Valutazione {
  decisione: Decisione
  nota: string
  requisiti: Record<string, { parere: ParereUmano; nota: string }>
  aggiornata?: string | null
  temi?: string[]
}

export interface Sistema {
  ruolo: Ruolo
  modelli: 'vivo' | 'finto' | 'coda'
  fonti: 'vivo' | 'registra' | 'ripeti' | 'finto'
  reale: boolean
  mancano: string[]
  chiavi: { anthropic: boolean; openalex: boolean }
  senza_password: boolean
  ambiti: Record<Modo, { usd: number; per_gruppo: number }>
  giorno: { tetto_usd: number; resto_usd: number } | null
}
