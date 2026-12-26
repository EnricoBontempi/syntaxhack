import { Link } from 'react-router'

import { useTitolo } from '../ganci'

export function NonTrovata({ titolo = 'This page does not exist', testo = 'The address may be wrong, or the page may have been removed.' }) {
  useTitolo(titolo)
  return (
    <div className="colonna py-20">
      <h1 className="titolo-1">{titolo}</h1>
      <p className="mt-4 max-w-[36rem] text-tenue">{testo}</p>
      <Link to="/" className="bottone mt-8">Go to all dossiers</Link>
    </div>
  )
}
