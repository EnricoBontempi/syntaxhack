import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router'

import { Cornice } from './componenti/Cornice'
import { Accesso } from './pagine/Accesso'
import { Candidato } from './pagine/Candidato'
import { Casa } from './pagine/Casa'
import { Corsa } from './pagine/Corsa'
import { Escluse } from './pagine/Escluse'
import { NonTrovata } from './pagine/NonTrovata'
import { Nuova } from './pagine/Nuova'
import { Requisiti } from './pagine/Requisiti'
import { PaginaRicerca, PassoGiusto } from './pagine/Ricerca'
import { Rimozione } from './pagine/Rimozione'
import { Risultati } from './pagine/Risultati'
import { Sistema } from './pagine/Sistema'
import { Testo } from './pagine/Testo'
import './stile.css'

createRoot(document.getElementById('radice')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<Cornice />}>
          <Route path="/" element={<Casa />} />
          <Route path="/new" element={<Nuova />} />
          <Route path="/system" element={<Sistema />} />
          <Route path="/accesso" element={<Accesso />} />
          <Route path="/r/:id" element={<PaginaRicerca />}>
            <Route index element={<PassoGiusto />} />
            <Route path="brief" element={<Testo />} />
            <Route path="requirements" element={<Requisiti />} />
            <Route path="run" element={<Corsa />} />
            <Route path="run/:persona" element={<Candidato provvisoria />} />
            <Route path="results" element={<Risultati />} />
            <Route path="results/left-out" element={<Escluse />} />
            <Route path="results/:persona" element={<Candidato />} />
            <Route path="*" element={<PassoGiusto />} />
          </Route>
          <Route path="/rimozione" element={<Rimozione />} />
          <Route path="*" element={<NonTrovata />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
