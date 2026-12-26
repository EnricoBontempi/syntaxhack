import { DECISIONI, TEMI } from '../testi'
import type { Decisione } from '../tipi'
import type { Giudizio, Salvataggio } from '../valutazioni'
import { Origine } from './Scheda'
import { ErroreCampo } from './Stati'

const DETTO: Record<Salvataggio, string> = { fermo: '', attesa: 'Saving…', salvo: 'Saved', errore: '' }

/** Cosa ne pensa chi legge. Sta accanto al dossier, non dentro. */
export function PannelloValutazione({ g, nome }: { g: Giudizio; nome: string }) {
  return (
    <section aria-labelledby="mia" className="non-stampare piano border-umano/45 px-5 py-5">
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="mia" className="titolo-2">Your review</h2><Origine di="umano" />
      </div>
      <fieldset className="mt-4">
        <legend className="sr-only">Your decision on {nome}</legend>
        <div className="space-y-2">
          {Object.entries(DECISIONI).map(([id, testo]) => (
            <label key={id} className="scelta scelta-umana !py-2.5">
              <input type="radio" name="decisione" checked={g.v.decisione === id} onChange={() => g.cambia({ decisione: id as Decisione })} />
              <span>{testo}</span>
            </label>
          ))}
        </div>
        {g.v.decisione && <button type="button" className="bottone-testo mt-1" onClick={() => g.cambia({ decisione: '' })}>Clear decision</button>}
      </fieldset>
      <label htmlFor="nota" className="mt-4 mb-1.5 block font-semibold">Notes</label>
      <textarea
        id="nota" rows={5} maxLength={4000} className="campo resize-y" value={g.v.nota} placeholder="Link your reasons to the requirements"
        onChange={(e) => g.cambia({ nota: e.target.value })} onBlur={() => void g.salva()}
      />
      <p className="piccolo mt-1 min-h-5 text-tenue" role="status">{DETTO[g.stato]}</p>
      {g.stato === 'errore' && (
        <div role="alert">
          <ErroreCampo id="errore-nota">Not saved. {g.errore}</ErroreCampo>
          <button type="button" className="bottone bottone-basso mt-2" onClick={() => void g.salva()}>Save again</button>
        </div>
      )}
      {g.temi.length > 0 && (
        <p className="piccolo mt-2 text-avviso" role="status">
          This note seems to mention {g.temi.map((x) => TEMI[x] ?? x).join(', ')}. That must not weigh on the choice of a person.
        </p>
      )}
      <p className="piccolo mt-2 border-t border-filo pt-3 text-tenue">
        Kept apart from the dossier and visible to whoever signs in with your password. Nobody is contacted or rejected from here.
      </p>
    </section>
  )
}
