import { useState } from 'react'
import { Link } from 'react-router'

import { api } from '../api'
import { Attesa, MessaggioErrore } from '../componenti/Stati'
import { useDati, useTitolo } from '../ganci'
import { T } from '../testi'
import type { Fuori } from '../tipi'
import { useContesto } from './Ricerca'

/** Chi è rimasto fuori, con il motivo scritto (R12). */
export function Escluse() {
  const { r } = useContesto()
  const { dati, errore, ricarica } = useDati(() => api.escluse(r.id), r.id)
  const [filtro, setFiltro] = useState('')
  useTitolo(`${T.fuori}: ${r.titolo}`)
  const cercato = semplice(filtro)
  const voci = dati?.persone.filter((p) => semplice(`${p.nome} ${p.ente}`).includes(cercato)) ?? []
  return (
    <div>
      <Link to={`/r/${r.id}/results`} className="collegamento">Back to results</Link>
      <h1 className="titolo-1 mt-4">{T.fuori}</h1>
      <p className="mt-3 max-w-[44rem] text-tenue">{T.fuori_testo}</p>
      {!dati && (errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa />)}
      {dati?.totale === 0 && <p className="mt-8">{T.fuori_vuoto}</p>}
      {dati && dati.totale > 0 && (
        <>
          <div className="mt-7 max-w-[22rem]">
            <label htmlFor="filtro" className="mb-1.5 block font-semibold">{T.cerca_nome}</label>
            <input id="filtro" type="search" className="campo" value={filtro} onChange={(e) => setFiltro(e.target.value)} />
          </div>
          <p className="piccolo mt-2 text-tenue" role="status">{T.mostrati(voci.length, dati.totale)}</p>
          {voci.length === 0 && <p className="mt-8">{T.fuori_nessuno}</p>}
          <Gruppo titolo={T.fuori_esaminate} voci={voci.filter((p) => p.stato === 'non_valida')} lingua={r.lingua} />
          <Gruppo titolo={T.fuori_escluse} voci={voci.filter((p) => p.stato === 'esclusa')} lingua={r.lingua} />
        </>
      )}
    </div>
  )
}

const semplice = (x: string) => x.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()

function Gruppo({ titolo, voci, lingua }: { titolo: string; voci: Fuori[]; lingua: string | null }) {
  if (!voci.length) return null
  return (
    <section className="mt-10">
      <h2 className="titolo-2">{titolo} <span className="text-tenue">({voci.length})</span></h2>
      <table className="tabella impilata mt-3">
        <thead>
          <tr>
            <th scope="col" className="w-[22%]">{T.persona}</th><th scope="col" className="w-[22%]">{T.ente}</th>
            <th scope="col" className="w-[8rem]">{T.ultimo}</th><th scope="col">{T.motivo}</th>
          </tr>
        </thead>
        <tbody>
          {voci.map((p) => (
            <tr key={p.id}>
              <th scope="row">{p.nome}</th><td data-nome={T.ente}>{p.ente || '–'}</td>
              <td data-nome={T.ultimo}>{p.ultimo || '–'}</td><td data-nome={T.motivo} lang={lingua ?? undefined}>{p.motivo}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
