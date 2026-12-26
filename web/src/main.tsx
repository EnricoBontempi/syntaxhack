import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router'

import { Cornice } from './componenti/Cornice'
import { applicaTema } from './componenti/Tema'
import { Accesso } from './pagine/Accesso'
import { Casa } from './pagine/Casa'
import { NonTrovata } from './pagine/NonTrovata'
import { PaginaRicerca } from './pagine/Ricerca'
import { Rimozione } from './pagine/Rimozione'
import './stile.css'

applicaTema()

createRoot(document.getElementById('radice')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<Cornice />}>
          <Route path="/" element={<Casa />} />
          <Route path="/accesso" element={<Accesso />} />
          <Route path="/r/:id" element={<PaginaRicerca />} />
          <Route path="/rimozione" element={<Rimozione />} />
          <Route path="*" element={<NonTrovata />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
