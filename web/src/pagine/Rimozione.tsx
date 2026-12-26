import type { ReactNode } from 'react'

import { api } from '../api'
import { useDati, useTitolo } from '../ganci'

export function Rimozione() {
  const { dati, errore } = useDati(api.rimozione, 'rimozione')
  useTitolo('What we keep and how to be removed')
  return (
    <article className="colonna py-14 md:py-20">
      <h1 className="titolo-1 max-w-[20ch]">What we keep, and how to be removed</h1>
      <p className="mt-5 max-w-[38rem] text-tenue">
        Talent Dossier helps companies find people through the papers and theses they have
        published. Your name may appear in a search because of one of those works.
      </p>
      <div className="mt-10">
        <Parte titolo="What we keep">
          <p>Professional information that is already public in papers and theses:</p>
          <ul className="mt-2 list-disc space-y-1 pl-5 marker:text-tenue">
            <li>your name, as printed on the work, and your ORCID if the work shows it;</li>
            <li>the institutions named on the work;</li>
            <li>the title, date and link of the work, with the co-authors, supervisor and funding it names;</li>
            <li>short extracts that describe the research.</li>
          </ul>
        </Parte>
        <Parte titolo="What we never do">
          <p>
            We do not look for email addresses or social profiles. We do not infer age, health,
            origin, family or opinions. We do not give anyone a score.
          </p>
        </Parte>
        <Parte titolo="For how long">
          <p>Searches, dossiers and the data behind them are deleted after 90 days.</p>
        </Parte>
        <Parte titolo="How to be removed">
          <Contatto contatto={dati?.contatto} errore={!!errore} />
          <p className="mt-3">
            Give your name and, if you can, one of your works, so that we do not remove someone
            else with the same name. Within 7 days you disappear from dossiers, ready-made
            searches and stored copies, and new searches will leave you out. You do not have to
            say why.
          </p>
        </Parte>
      </div>
    </article>
  )
}

function Parte({ titolo, children }: { titolo: string; children: ReactNode }) {
  return (
    <section className="grid gap-x-12 gap-y-2 border-t border-filo py-7 lg:grid-cols-[14rem_minmax(0,40rem)]">
      <h2 className="titolo-3">{titolo}</h2>
      <div>{children}</div>
    </section>
  )
}

function Contatto({ contatto, errore }: { contatto: string | undefined; errore: boolean }) {
  if (errore) return <p role="alert">The contact could not be loaded. Reload the page to try again.</p>
  if (contatto === undefined) return <p role="status">Loading the contact…</p>
  if (!contatto) return <p>The contact is not configured yet.</p>
  const indirizzo = /^[^\s@]+@[^\s@]+$/.test(contatto) ? `mailto:${contatto}`
    : /^https?:\/\//.test(contatto) ? contatto : ''
  return (
    <p>
      Write to{' '}
      {indirizzo ? <a className="collegamento font-semibold" href={indirizzo}>{contatto}</a> : <strong>{contatto}</strong>}.
    </p>
  )
}
