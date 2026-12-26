import { Icona } from '../componenti/Segni'
import { giornoEOra } from '../formato'
import { lavoro } from '../agenti'
import { Ferma, useContesto } from './Ricerca'

/** Il testo di partenza e come è stata impostata la ricerca. Intanto si leggono i requisiti. */
export function Testo() {
  const { r, quadro, ricarica } = useContesto()
  const aperti = quadro?.agenti.find((a) => a.id === 'requisiti')
  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div>
        {r.stato === 'requisiti' && (
          <section aria-labelledby="lettura" className="piano mb-8 border-vivo/60 px-5 py-6 sm:px-7">
            <h1 id="lettura" className="titolo-2 flex items-baseline gap-2.5">
              <Icona forma="attesa" className="translate-y-0.5 text-vivo" /> Reading the job description
            </h1>
            <p className="mt-2 max-w-[42rem] text-tenue" role="status">
              {aperti?.svolti
                ? 'Requirements read. Counting how many papers and theses exist on each one.'
                : aperti?.attive[0]?.stato === 'in_riprova' ? 'The first answer did not pass the checks. Asking again.'
                  : `${lavoro('requisiti', '1')} and listing what can be checked in publications.`}{' '}
              You will review the list before anything is searched.
            </p>
            <div className="mt-4"><Ferma r={r} ricarica={ricarica} etichetta="Cancel this search" testo="Nothing has been searched yet." /></div>
          </section>
        )}
        <h2 className="titolo-2">Job description</h2>
        <p className="piano mt-3 px-5 py-5 whitespace-pre-line sm:px-7" lang={r.lingua ?? undefined}>{r.testo}</p>
      </div>
      <dl className="self-start lg:sticky lg:top-6">
        <Voce nome="Scope">{r.modo === 'demo' ? 'Quick: up to 5 people examined' : 'Full: up to 20 people examined'}</Voce>
        <Voce nome="Sources">{r.finto ? 'Demo, invented people' : r.modo_fonti === 'ripeti' ? 'Recorded answers from real archives' : 'Real archives'}</Voce>
        <Voce nome="Created"><time dateTime={r.creata}>{giornoEOra(r.creata)}</time></Voce>
        {r.finita && <Voce nome="Ended"><time dateTime={r.finita}>{giornoEOra(r.finita)}</time></Voce>}
      </dl>
    </div>
  )
}

function Voce({ nome, children }: { nome: string; children: React.ReactNode }) {
  return (
    <div className="border-t border-filo py-3">
      <dt className="piccolo text-tenue">{nome}</dt>
      <dd>{children}</dd>
    </div>
  )
}
