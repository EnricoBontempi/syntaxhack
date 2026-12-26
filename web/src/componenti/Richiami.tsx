import { createContext, useContext } from 'react'

import type { Testi } from '../testi'
import type { Prova } from '../tipi'

/** Le prove di una stessa etichetta citate insieme: è ciò che il pannello apre. */
export interface Citazione {
  prove: Prova[]
  tutte: Prova[]
  persona: string
}

export const ApriProva = createContext<(c: Citazione) => void>(() => {})

/** I richiami [P1] [T1] dopo un'affermazione: ognuno apre l'estratto. */
export function Richiami({ ids, prove, persona, t }: { ids: string[]; prove: Prova[]; persona: string; t: Testi }) {
  const apri = useContext(ApriProva)
  const citate = prove.filter((p) => ids.includes(p.id))
  const etichette = [...new Set(citate.map((p) => p.etichetta))]
  return etichette.map((e) => {
    const sue = citate.filter((p) => p.etichetta === e)
    return (
      <button
        key={e} type="button" className="richiamo" aria-haspopup="dialog"
        aria-label={`${t.apri_prova} ${e}: ${sue[0]!.titolo}`}
        onClick={() => apri({ prove: sue, tutte: prove.filter((p) => p.etichetta === e), persona })}
      >
        [{e}]
      </button>
    )
  })
}
