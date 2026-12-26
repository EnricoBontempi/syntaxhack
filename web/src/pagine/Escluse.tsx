import { useState } from 'react'
import { Link } from 'react-router'

import { api } from '../api'
import { Attesa, MessaggioErrore } from '../componenti/Stati'
import { useDati, useTitolo } from '../ganci'
import type { Testi } from '../testi'
import type { Fuori, Ricerca } from '../tipi'

/** Chi è rimasto fuori, con il motivo scritto (R12). */
export function Escluse({ ricerca, titolo, t }: { ricerca: Ricerca; titolo: string; t: Testi }) {
  const { dati, errore, ricarica } = useDati(() => api.escluse(ricerca.id), ricerca.id)
  const [filtro, setFiltro] = useState('')
  useTitolo(`${t.fuori}: ${titolo}`)
  const cercato = semplice(filtro)
  const voci = dati?.persone.filter((p) => semplice(`${p.nome} ${p.ente}`).includes(cercato)) ?? []
  return (
    <div lang={t.codice} className="colonna py-12 md:py-16">
      <Link to={`/r/${ricerca.id}`} className="collegamento">← {t.torna}</Link>
      <h1 className="titolo-1 mt-5">{t.fuori}</h1>
      <p className="mt-2 text-tenue">{titolo}</p>
      <p className="mt-4 max-w-[40rem]">{t.fuori_testo}</p>
      {!dati && (errore ? <MessaggioErrore testo={errore.message} riprova={() => void ricarica()} /> : <Attesa />)}
      {dati?.totale === 0 && <p className="mt-10">{t.fuori_vuoto}</p>}
      {dati && dati.totale > 0 && (
        <>
          <div className="mt-8 max-w-[22rem]">
            <label htmlFor="filtro" className="mb-1.5 block font-semibold">{t.cerca_nome}</label>
            <input id="filtro" type="search" className="campo" value={filtro} onChange={(e) => setFiltro(e.target.value)} />
          </div>
          <p className="piccolo mt-2 text-tenue" role="status">{t.mostrati(voci.length, dati.totale)}</p>
          {voci.length === 0 && <p className="mt-8">{t.fuori_nessuno}</p>}
          <Gruppo titolo={t.fuori_esaminate} voci={voci.filter((p) => p.stato === 'non_valida')} t={t} />
          <Gruppo titolo={t.fuori_escluse} voci={voci.filter((p) => p.stato === 'esclusa')} t={t} />
        </>
      )}
    </div>
  )
}

const semplice = (x: string) => x.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()

function Gruppo({ titolo, voci, t }: { titolo: string; voci: Fuori[]; t: Testi }) {
  if (!voci.length) return null
  return (
    <section className="mt-12">
      <h2 className="titolo-2">{titolo} <span className="text-tenue">({voci.length})</span></h2>
      <table className="tabella impilata mt-4">
        <thead>
          <tr>
            <th scope="col" className="w-[22%]">{t.persona}</th>
            <th scope="col" className="w-[22%]">{t.ente}</th>
            <th scope="col" className="w-[8rem]">{t.ultimo}</th>
            <th scope="col">{t.motivo}</th>
          </tr>
        </thead>
        <tbody>
          {voci.map((p) => (
            <tr key={p.id}>
              <th scope="row">{p.nome}</th>
              <td data-nome={t.ente}>{p.ente || '–'}</td>
              <td data-nome={t.ultimo}>{p.ultimo || '–'}</td>
              <td data-nome={t.motivo}>{p.motivo}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
