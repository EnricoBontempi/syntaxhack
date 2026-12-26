import type {
  Dossier, Elenco, Fuori, Modo, RequisitoScelto, Ricerca, Ruolo, StatoLink,
} from './tipi'

/** Lanciato sulla finestra quando serve la password: lo ascolta la cornice. */
export const SERVE_ACCESSO = 'serve-accesso'

export class ErroreApi extends Error {
  constructor(readonly stato: number, messaggio: string, readonly dettaglio: unknown = null) {
    super(messaggio)
  }
}

async function chiedi<T>(metodo: string, percorso: string, corpo?: unknown): Promise<T> {
  let risposta: Response
  try {
    risposta = await fetch(percorso, {
      method: metodo,
      headers: corpo === undefined ? {} : { 'Content-Type': 'application/json' },
      body: corpo === undefined ? null : JSON.stringify(corpo),
    })
  } catch {
    throw new ErroreApi(0, 'The server cannot be reached. Check your connection and try again.')
  }
  if (risposta.ok) {
    return (risposta.status === 204 ? undefined : await risposta.json()) as T
  }
  const dettaglio: unknown = (await risposta.json().catch(() => null))?.detail ?? null
  if (risposta.status === 401 && percorso !== '/api/accesso') {
    window.dispatchEvent(new Event(SERVE_ACCESSO))
  }
  throw new ErroreApi(risposta.status, messaggio(risposta.status, dettaglio), dettaglio)
}

function messaggio(stato: number, dettaglio: unknown): string {
  if (typeof dettaglio === 'string') return dettaglio
  if (stato === 422) return 'Some of the information is not valid. Check it and try again.'
  return 'Something went wrong on our side. Try again in a moment.'
}

const una = (id: string) => `/api/ricerche/${encodeURIComponent(id)}`

export const api = {
  accesso: () => chiedi<{ ruolo: Ruolo | null }>('GET', '/api/accesso'),
  entra: (password: string) => chiedi<{ ruolo: Ruolo }>('POST', '/api/accesso', { password }),
  esci: () => chiedi<void>('DELETE', '/api/accesso'),
  rimozione: () => chiedi<{ contatto: string }>('GET', '/api/rimozione'),
  elenco: () => chiedi<Elenco>('GET', '/api/ricerche'),
  nuova: (titolo: string, testo: string, modo: Modo) =>
    chiedi<{ id: string }>('POST', '/api/ricerche', { titolo, testo, modo }),
  ricerca: (id: string) => chiedi<Ricerca>('GET', una(id)),
  conferma: (id: string, requisiti: RequisitoScelto[]) =>
    chiedi<{ stato: string }>('POST', `${una(id)}/conferma`, { requisiti }),
  ferma: (id: string) => chiedi<{ stato: string }>('POST', `${una(id)}/ferma`),
  riprova: (id: string) => chiedi<{ stato: string }>('POST', `${una(id)}/riprova`),
  dossier: (id: string) => chiedi<Dossier>('GET', `${una(id)}/dossier`),
  escluse: (id: string) => chiedi<{ totale: number; persone: Fuori[] }>('GET', `${una(id)}/escluse`),
  link: (id: string, prova: string) =>
    chiedi<{ url: string; stato: StatoLink }>('GET', `${una(id)}/prove/${encodeURIComponent(prova)}/link`),
  eventi: (id: string, dopo: number) => `${una(id)}/eventi?dopo=${dopo}`,
  markdown: (id: string) => `${una(id)}/dossier.md`,
}
