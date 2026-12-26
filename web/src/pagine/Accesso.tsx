import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router'

import { api } from '../api'
import { ErroreCampo } from '../componenti/Stati'
import { testoErrore, useTitolo } from '../ganci'

/** Si torna solo a pagine nostre. */
export const ritorno = (da: string | null) =>
  da && /^\/(?![/\\])/.test(da) && !da.startsWith('/accesso') ? da : '/'

export function Accesso() {
  const [ricerca] = useSearchParams()
  const vai = useNavigate()
  const [password, setPassword] = useState('')
  const [errore, setErrore] = useState('')
  const [invio, setInvio] = useState(false)
  const campo = useRef<HTMLInputElement>(null)
  const meta = ritorno(ricerca.get('da'))
  useTitolo('Sign in')

  useEffect(() => {
    api.accesso().then(({ ruolo }) => { if (ruolo) vai(meta, { replace: true }) }, () => {})
  }, [meta, vai])

  const entra = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!password) return setErrore('Enter the password.')
    setInvio(true)
    try {
      await api.entra(password)
      vai(meta, { replace: true })
    } catch (err) {
      setErrore(testoErrore(err))
      setInvio(false)
      campo.current?.select()
    }
  }

  return (
    <div className="colonna grid gap-x-16 gap-y-10 py-16 md:py-24 lg:grid-cols-[minmax(0,1fr)_24rem]">
      <div>
        <h1 className="titolo-1 max-w-[16ch]">People found in papers and theses, with the evidence</h1>
        <p className="mt-5 max-w-[34rem] text-tenue">
          Talent Dossier turns a job description into a dossier of ten people at most. Every claim
          links to the sentence it comes from.
        </p>
      </div>
      <form onSubmit={(e) => void entra(e)} noValidate className="self-start border-t-2 border-inchiostro pt-5">
        <label htmlFor="password" className="mb-1.5 block font-semibold">Password</label>
        <input
          ref={campo} id="password" type="password" className="campo" autoComplete="current-password"
          value={password} onChange={(e) => setPassword(e.target.value)} maxLength={200}
          aria-invalid={!!errore} aria-describedby={errore ? 'errore-password' : 'aiuto-password'}
        />
        <div role="alert">{errore && <ErroreCampo id="errore-password">{errore}</ErroreCampo>}</div>
        <button type="submit" className="bottone bottone-primo mt-5 w-full" disabled={invio}>
          {invio ? 'Signing in…' : 'Sign in'}
        </button>
        <p id="aiuto-password" className="piccolo mt-4 text-tenue">
          The password is on the project submission page.
        </p>
      </form>
    </div>
  )
}
