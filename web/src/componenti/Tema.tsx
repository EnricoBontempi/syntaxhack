import { useState } from 'react'

const CHIAVE = 'tema'
const SCELTE = { auto: 'Automatic', light: 'Light', dark: 'Dark' } as const
type Tema = keyof typeof SCELTE

function salvato(): Tema {
  try {
    const t = localStorage.getItem(CHIAVE)
    return t === 'light' || t === 'dark' ? t : 'auto'
  } catch {
    return 'auto'
  }
}

export function applicaTema(tema: Tema = salvato()): void {
  if (tema === 'auto') delete document.documentElement.dataset.tema
  else document.documentElement.dataset.tema = tema
}

export function SceltaTema() {
  const [tema, setTema] = useState<Tema>(salvato)
  const cambia = (nuovo: Tema) => {
    setTema(nuovo)
    applicaTema(nuovo)
    try {
      localStorage.setItem(CHIAVE, nuovo)
    } catch { /* memoria chiusa: vale solo per questa pagina */ }
  }
  return (
    <label className="inline-flex items-center gap-2">
      Appearance
      <select
        className="min-h-8 rounded-[3px] border border-bordo bg-carta px-1.5 text-inchiostro"
        value={tema} onChange={(e) => cambia(e.target.value as Tema)}
      >
        {Object.entries(SCELTE).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}
      </select>
    </label>
  )
}
