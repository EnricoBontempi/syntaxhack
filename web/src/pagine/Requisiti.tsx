import { Conferma, Rifiutati, SuFonti } from '../componenti/Conferma'
import { Segno, StatoDellaFonte } from '../componenti/Segni'
import { T } from '../testi'
import { FONTI } from '../tipi'
import { useContesto } from './Ricerca'

/** Prima della ricerca si correggono; dopo si rileggono com'erano, con cosa hanno risposto le fonti. */
export function Requisiti() {
  const { r, ricarica } = useContesto()
  if (r.stato === 'da_confermare') return <Conferma ricerca={r} ricarica={ricarica} />
  const usati = r.requisiti.filter((q) => !q.rifiutato)
  return (
    <div className="grid gap-x-12 gap-y-10 lg:grid-cols-[minmax(0,1fr)_21rem]">
      <div>
        <h1 className="titolo-1">Requirements</h1>
        <p className="mt-3 text-tenue">{r.confermata ? 'As you confirmed them. They cannot change once the search has started.' : 'As they were read. The search did not start.'}</p>
        <ul className="mt-6 space-y-3">
          {usati.map((q) => (
            <li key={q.id} className="piano px-5 py-4">
              <p className="piccolo text-tenue">{T[q.tipo]}</p>
              <p className="font-semibold" lang={r.lingua ?? undefined}>{q.testo}</p>
              {q.verificabile
                ? <p className="piccolo mt-1.5 text-tenue">Searched as: {q.termini.join(', ')}</p>
                : <p className="piccolo mt-1.5"><Segno forma="punti">Papers and theses cannot verify this.</Segno> <span className="text-tenue" lang={r.lingua ?? undefined}>{q.perche_no}</span></p>}
              {q.verificabile && r.stati.some((x) => x.requisito_id === q.id) && (
                <p className="piccolo mt-2 flex flex-wrap gap-x-6 gap-y-1">
                  {FONTI.map((f) => {
                    const x = r.stati.find((y) => y.requisito_id === q.id && y.fonte === f)
                    return x && (
                      <span key={f} className="inline-flex gap-1.5">
                        <span className="text-tenue">{T.fonti[f]}</span> <StatoDellaFonte stato={x.stato} />
                        {x.lavori > 0 && <span className="text-tenue">{T.lavori(x.lavori)}</span>}
                      </span>
                    )
                  })}
                </p>
              )}
            </li>
          ))}
        </ul>
        <Rifiutati voci={r.requisiti.filter((q) => q.rifiutato)} lingua={r.lingua} />
      </div>
      {r.giudizio && <aside className="piano self-start px-5 py-5 lg:sticky lg:top-6"><SuFonti g={r.giudizio} voci={[]} /></aside>}
    </div>
  )
}
