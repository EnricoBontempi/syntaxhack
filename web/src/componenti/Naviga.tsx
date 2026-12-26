import { useEffect, useState } from 'react'
import { Link } from 'react-router'

import type { Testi } from '../testi'

export interface Tappa {
  id: string
  nome: string
  posto?: number
}

/** Colonna fissa sul computer, barra in alto sul telefono. */
export function Naviga({ tappe, fuori, t }: { tappe: Tappa[]; fuori: string; t: Testi }) {
  const attuale = useTappa(tappe)
  const posto = tappe.findIndex((x) => x.id === attuale)
  const vai = (tappa: Tappa | undefined) => {
    const punto = tappa && document.getElementById(tappa.id)
    if (!punto) return
    punto.scrollIntoView()
    punto.querySelector<HTMLElement>('h1, h2')?.focus({ preventScroll: true })
    history.replaceState(history.state, '', `#${tappa.id}`)
  }
  return (
    <>
      <nav aria-label={t.vai_a} className="non-stampare hidden lg:block">
        <ul className="piccolo sticky top-6 mt-14 max-h-[calc(100dvh-3rem)] overflow-y-auto py-1 pl-1">
          {tappe.map((x) => (
            <li key={x.id} className={x.posto !== undefined ? '' : 'mb-1'}>
              <a
                href={`#${x.id}`} aria-current={x.id === attuale ? 'location' : undefined}
                className={`grid grid-cols-[1.6rem_1fr] border-l-2 py-1.5 pl-3 ${x.id === attuale ? 'border-accento font-semibold' : 'border-filo text-tenue hover:text-inchiostro'}`}
              >
                {x.posto !== undefined && <span className="tabular-nums">{x.posto}</span>}
                <span className={x.posto === undefined ? 'col-span-2' : ''}>{x.nome}</span>
              </a>
            </li>
          ))}
          <li className="mt-1 border-l-2 border-filo">
            <Link to={fuori} className="block py-1.5 pl-3 text-tenue hover:text-inchiostro">{t.fuori}</Link>
          </li>
        </ul>
      </nav>

      <nav aria-label={t.vai_a} className="non-stampare sticky top-0 z-20 -mx-5 flex items-center gap-2 border-b border-filo bg-carta px-5 py-1.5 md:-mx-10 md:px-10 lg:hidden">
        <Freccia nome={t.precedente} verso="su" spenta={posto <= 0} premi={() => vai(tappe[posto - 1])} />
        <select
          aria-label={t.vai_a} value={attuale} onChange={(e) => vai(tappe.find((x) => x.id === e.target.value))}
          className="piccolo min-h-11 min-w-0 flex-1 rounded-[3px] border border-bordo bg-carta px-2"
        >
          {tappe.map((x) => <option key={x.id} value={x.id}>{x.posto !== undefined ? `${x.posto}. ${x.nome}` : x.nome}</option>)}
        </select>
        <Freccia nome={t.successiva} verso="giu" spenta={posto >= tappe.length - 1} premi={() => vai(tappe[posto + 1])} />
        <Link to={fuori} className="piccolo collegamento shrink-0 py-2">{t.fuori_breve}</Link>
      </nav>
    </>
  )
}

function Freccia({ nome, verso, spenta, premi }: { nome: string; verso: 'su' | 'giu'; spenta: boolean; premi: () => void }) {
  return (
    <button type="button" className="bottone !min-h-11 !w-11 shrink-0 !p-0" aria-label={nome} disabled={spenta} onClick={premi}>
      <svg viewBox="0 0 12 12" className="size-3" aria-hidden="true">
        <path d={verso === 'su' ? 'm1.5 8 4.5-4.5L10.5 8' : 'm1.5 4 4.5 4.5L10.5 4'} stroke="currentColor" strokeWidth="1.7" fill="none" />
      </svg>
    </button>
  )
}

/** Quale parte si sta leggendo: l'ultima il cui inizio ha passato la cima dello schermo. */
function useTappa(tappe: Tappa[]): string {
  const [attuale, setAttuale] = useState(tappe[0]!.id)
  useEffect(() => {
    let atteso = 0
    const misura = () => {
      atteso = 0
      const passate = tappe.filter((x) => (document.getElementById(x.id)?.getBoundingClientRect().top ?? Infinity) < 120)
      const inFondo = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4
      setAttuale((inFondo && window.scrollY > 0 ? tappe.at(-1)! : passate.at(-1) ?? tappe[0]!).id)
    }
    const scorri = () => { atteso ||= requestAnimationFrame(misura) }
    misura()
    window.addEventListener('scroll', scorri, { passive: true })
    window.addEventListener('resize', scorri)
    return () => {
      cancelAnimationFrame(atteso)
      window.removeEventListener('scroll', scorri)
      window.removeEventListener('resize', scorri)
    }
  }, [tappe])
  return attuale
}
