import { useEffect, useRef, useState } from 'react'

import { conPaese } from '../formato'
import type { Testi } from '../testi'
import type { Dossier, Scheda, TipoRequisito } from '../tipi'
import { Richiami } from './Richiami'
import { Esito, Segno } from './Segni'

const TIPI: TipoRequisito[] = ['indispensabile', 'secondario']

/** Candidati sulle righe, requisiti sulle colonne. Il nome resta fermo mentre si scorre. */
export function Confronto({ d, t }: { d: Dossier; t: Testi }) {
  const colonne = TIPI.flatMap((tipo) => d.persone[0]!.requisiti.filter((r) => r.tipo === tipo))
  const pari = d.persone.some((p) => p.pari)
  const { rif, scorre } = useScorre()
  return (
    <section id="confronto" aria-labelledby="confronto-titolo" className="mt-16 scroll-mt-20 lg:scroll-mt-6">
      <h2 id="confronto-titolo" className="titolo-2">{t.confronto}</h2>
      <p className="mt-1.5 max-w-[46rem] text-tenue">{t.regola} {pari && t.a_pari}</p>
      {scorre && <p className="non-stampare piccolo mt-1 text-tenue">{t.scorri}</p>}
      <div ref={rif} className="scorre mt-4 overflow-x-auto" tabIndex={0} role="region" aria-labelledby="confronto-titolo">
        <table className="tabella" style={{ minWidth: `${10 + colonne.length * 8.2}rem` }}>
          <thead>
            <tr>
              <td className="sticky left-0 z-10 bg-carta !border-0" />
              {TIPI.map((tipo) => {
                const quante = colonne.filter((r) => r.tipo === tipo).length
                return quante ? (
                  <th key={tipo} scope="colgroup" colSpan={quante} className="!border-0 !pb-0 text-tenue">{t[tipo]}</th>
                ) : null
              })}
            </tr>
            <tr>
              <th scope="col" className="sticky left-0 z-10 w-[10.5rem] min-w-[9rem] bg-carta">{t.persona}</th>
              {colonne.map((r) => (
                <th key={r.requisito_id} scope="col" className="min-w-[8.2rem] !font-normal">{r.testo}</th>
              ))}
            </tr>
          </thead>
          <tbody>{d.persone.map((p) => <Riga key={p.id} p={p} colonne={colonne.map((r) => r.requisito_id)} t={t} />)}</tbody>
        </table>
      </div>
    </section>
  )
}

function Riga({ p, colonne, t }: { p: Scheda; colonne: string[]; t: Testi }) {
  const aperti = p.dubbi.filter((d) => d.stato === 'aperta').length
  return (
    <tr>
      <th scope="row" className="sticky left-0 z-10 bg-carta">
        <span className="piccolo block font-normal text-tenue">
          {t.posto} {p.posto}{p.pari && `, ${t.pari}`}
        </span>
        <a href={`#${p.id}`} className="underline decoration-filo decoration-1 underline-offset-4 hover:decoration-accento">{p.nome}</a>
        {p.enti[0] && <span className="piccolo mt-0.5 block font-normal text-tenue">{conPaese(p.enti[0], t.lingua)}</span>}
        {p.unione.esito === 'probabile' && (
          <span className="piccolo mt-0.5 block text-avviso"><Segno forma="errore">{t.probabile}</Segno></span>
        )}
        {aperti > 0 && (
          <span className="piccolo mt-0.5 block text-avviso"><Segno forma="bandiera">{t.dubbi_aperti(aperti)}</Segno></span>
        )}
      </th>
      {colonne.map((id) => {
        const r = p.requisiti.find((x) => x.requisito_id === id)
        return (
          <td key={id}>
            {r && (
              <>
                <Esito esito={r.esito} mancante={r.motivo_mancante} t={t} />
                {r.prove.length > 0 && <span className="block"><Richiami ids={r.prove} prove={p.prove} persona={p.nome} t={t} /></span>}
              </>
            )}
          </td>
        )
      })}
    </tr>
  )
}

/** Il consiglio di scorrere serve solo se la tabella non entra. */
function useScorre() {
  const rif = useRef<HTMLDivElement>(null)
  const [scorre, setScorre] = useState(false)
  useEffect(() => {
    const d = rif.current
    if (!d) return
    const guarda = new ResizeObserver(() => setScorre(d.scrollWidth > d.clientWidth + 1))
    guarda.observe(d)
    return () => guarda.disconnect()
  }, [])
  return { rif, scorre }
}
