import type { Spesa } from './tipi'

const locale = (lingua: string) => (lingua === 'it' ? 'it-IT' : 'en-GB')

export function data(iso: string, lingua = 'en'): string {
  // "2026" e "2026-05" restano imprecise: non si inventa il giorno.
  const [anno, mese, giorno] = iso.slice(0, 10).split('-')
  if (!mese) return iso
  const d = new Date(Date.UTC(Number(anno), Number(mese) - 1, Number(giorno ?? 1)))
  if (Number.isNaN(d.getTime())) return iso
  return new Intl.DateTimeFormat(locale(lingua), {
    year: 'numeric', month: 'long', ...(giorno ? { day: 'numeric' } : {}), timeZone: 'UTC',
  }).format(d)
}

/** "Italy" da "IT": il paese dell'ente, scritto per esteso nella lingua del dossier. */
export function conPaese(ente: { nome: string; paese?: string } | undefined, lingua: string): string {
  if (!ente) return ''
  if (!ente.paese) return ente.nome
  return `${ente.nome}, ${new Intl.DisplayNames(locale(lingua), { type: 'region' }).of(ente.paese) ?? ente.paese}`
}

export const numero = (n: number, lingua = 'en') =>
  new Intl.NumberFormat(locale(lingua)).format(n)

export const dollari = (n: number) =>
  n > 0 && n < 0.01 ? 'less than $0.01' : `$${n.toFixed(n % 1 === 0 ? 0 : 2)}`

export function durata(da: string, a: number): string {
  const s = Math.max(0, Math.floor((a - Date.parse(da)) / 1000))
  const [h, m] = [Math.floor(s / 3600), Math.floor((s % 3600) / 60)]
  if (h) return `${h} h ${m} min`
  return m ? `${m} min ${s % 60} s` : `${s} s`
}

export const plurale = (n: number, uno: string, molti: string) =>
  `${numero(n)} ${n === 1 ? uno : molti}`

export const costoIgnoto = (s: Spesa) =>
  s.sconosciute > 0 ? dollari(s.sconosciute_massimo_usd) : ''

/** "14:03:27", nell'ora di chi guarda. */
export const ora = (iso: string) =>
  new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' })

export const giornoEOra = (iso: string) =>
  new Date(iso).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

export const millesimi = (ms: number) =>
  ms < 1000 ? `${ms} ms` : ms < 60_000 ? `${(ms / 1000).toFixed(1)} s` : `${Math.round(ms / 60_000)} min`
