import { useEffect, useRef, type ReactNode } from 'react'

/** Finestra nativa: tiene il fuoco dentro, si chiude con Esc e lo restituisce a chi l'ha aperta. */
export function Dialogo({ aperto, chiudi, etichetta, className, lang, children }: {
  aperto: boolean
  chiudi: () => void
  etichetta: string
  className: string
  lang?: string
  children: ReactNode
}) {
  const rif = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = rif.current
    if (!d) return
    if (aperto && !d.open) d.showModal()
    if (!aperto && d.open) d.close()
  }, [aperto])
  return (
    <dialog
      ref={rif} aria-labelledby={etichetta} className={className} lang={lang} onClose={chiudi}
      onClick={(e) => { if (e.target === rif.current) rif.current.close() }}
      onKeyDown={(e) => giraDentro(e, rif.current)}
    >
      {aperto && <div className="min-h-full p-6 sm:p-7">{children}</div>}
    </dialog>
  )
}

/** Dall'ultimo elemento si torna al primo, senza passare dai comandi del browser. */
function giraDentro(e: React.KeyboardEvent, d: HTMLDialogElement | null): void {
  if (e.key !== 'Tab' || !d) return
  const tutti = [...d.querySelectorAll<HTMLElement>('button:not(:disabled), a[href], input, select, textarea')]
  const [primo, ultimo] = [tutti[0], tutti.at(-1)]
  const qui = document.activeElement
  if (!e.shiftKey && qui === ultimo) { e.preventDefault(); primo?.focus() }
  if (e.shiftKey && (qui === primo || qui === d)) { e.preventDefault(); ultimo?.focus() }
}
