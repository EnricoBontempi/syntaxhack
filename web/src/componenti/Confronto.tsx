import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'

import { conPaese } from '../formato'
import { T } from '../testi'
import type { Dossier, Scheda, TipoRequisito } from '../tipi'
import { Richiami } from './Richiami'
import { Esito } from './Segni'

const TIPI: TipoRequisito[] = ['indispensabile', 'secondario']

/** Persone sulle righe, requisiti sulle colonne. Il nome resta fermo mentre si scorre. */
export function Confronto({ d, persone }: { d: Dossier; persone: Scheda[] }) {
  const colonne = TIPI.flatMap((tipo) => persone[0]!.requisiti.filter((r) => r.tipo === tipo))
  const { rif, scorre } = useScorre()
  return (
    <div className="mt-4">
      {scorre && <p className="non-stampare piccolo mb-2 text-tenue">{T.scorri}</p>}
      <div ref={rif} className="scorre piano overflow-x-auto px-5 py-3" tabIndex={0} role="region" aria-label={T.confronto}>
        <table className="tabella" style={{ minWidth: `${11 + colonne.length * 9}rem` }}>
          <thead>
            <tr>
              <th scope="col" className="sticky left-0 z-10 w-[11rem] min-w-[8.5rem] bg-piano">{T.persona}</th>
              {colonne.map((r) => (
                <th key={r.requisito_id} scope="col" className="min-w-[9rem] !text-testo" lang={d.lingua}>
                  {r.testo}<span className="piccolo block text-tenue" lang="en">{T[r.tipo]}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {persone.map((p) => (
              <tr key={p.id}>
                <th scope="row" className="sticky left-0 z-10 bg-piano">
                  <span className="piccolo block font-normal text-tenue">{T.posto} {p.posto}{p.pari && `, ${T.pari}`}</span>
                  <Link to={`/r/${d.ricerca_id}/results/${p.id}`} className="underline decoration-bordo underline-offset-4 hover:decoration-fonte">{p.nome}</Link>
                  {p.enti[0] && <span className="piccolo block font-normal text-tenue">{conPaese(p.enti[0], 'en')}</span>}
                </th>
                {colonne.map(({ requisito_id: id }) => {
                  const r = p.requisiti.find((x) => x.requisito_id === id)
                  return (
                    <td key={id}>
                      {r && <><Esito esito={r.esito} mancante={r.motivo_mancante} />{r.prove.length > 0 && <span className="mt-1 -ml-[0.15rem] block"><Richiami ids={r.prove} prove={p.prove} persona={p.nome} /></span>}</>}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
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
