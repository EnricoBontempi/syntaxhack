import { expect, test, type Page } from '@playwright/test'

/** Dalla job description alla prova, con modelli e fonti finti. Tutte le persone sono inventate. */

const DATA = /\d{1,2} \w+ 20\d\d/

async function finoAllaConferma(page: Page, aggiunta = ''): Promise<void> {
  await page.goto('/')
  await page.getByRole('button', { name: 'Use a sample' }).click()
  const testo = page.getByLabel('Job description')
  await expect(testo).toHaveValue(/large-eddy simulation/)
  if (aggiunta) await testo.fill((await testo.inputValue()).replace('- Validation', `- ${aggiunta}\n- Validation`))
  await page.getByRole('button', { name: 'Read the requirements' }).click()
  await expect(page.getByRole('heading', { name: 'Confirm the requirements' })).toBeVisible()
}

async function finoAlDossier(page: Page): Promise<void> {
  await finoAllaConferma(page)
  await page.getByRole('button', { name: 'Confirm and search' }).click()
  await expect(page.getByRole('heading', { name: 'Comparison' })).toBeVisible({ timeout: 30_000 })
}

const senzaScorrere = async (page: Page) =>
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0)

test('R1, R6: dalla job description alla prova, in due clic', async ({ page }) => {
  await finoAllaConferma(page)
  await expect(page.getByRole('heading', { name: 'Papers and theses suit this role' })).toBeVisible()
  await expect(page.getByText('$12')).toBeVisible()
  // La ricerca finta finisce in pochi istanti: qui resta "in corso" finché non si è visto l'avanzamento.
  let visto = false
  await page.route(/\/api\/ricerche\/[^/]+$/, async (rotta) => {
    const risposta = await rotta.fetch()
    const r = await risposta.json()
    if (r.stato === 'finita' && !visto) return rotta.fulfill({ json: { ...r, stato: 'in_corso', passo: 'esame' } })
    return rotta.fulfill({ response: risposta })
  })
  await page.getByRole('button', { name: 'Confirm and search' }).click()
  await expect(page.getByRole('list', { name: 'Stages' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Requirements and sources' })).toBeVisible()
  await expect(page.getByText('$12')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Stop and write the dossier' })).toBeVisible()
  visto = true
  await page.reload()

  await expect(page.getByRole('heading', { name: 'Limits' })).toBeVisible({ timeout: 30_000 })
  const richiamo = page.getByRole('region', { name: 'Comparison' }).getByRole('button', { name: /^Open evidence/ }).first()
  await richiamo.click()
  const pannello = page.getByRole('dialog')
  await expect(pannello.locator('blockquote').first()).toHaveText(/“.{15,}”/)
  await expect(pannello.getByRole('link', { name: 'Open the source' })).toHaveAttribute('href', /^https:\/\//)
  await expect(pannello.locator('dl > div', { hasText: 'Date of source' }).locator('dd')).toHaveText(/20\d\d/)
  await expect(pannello.locator('dl > div', { hasText: 'Read on' }).locator('dd')).toHaveText(DATA)
  await expect(pannello.locator('dl > div', { hasText: 'Author position' })).toBeVisible()

  // Da tastiera: il fuoco resta dentro, Esc chiude e lo restituisce.
  for (let n = 0; n < 5; n++) {
    await page.keyboard.press('Tab')
    expect(await page.evaluate(() => !!document.activeElement?.closest('dialog'))).toBe(true)
  }
  await page.keyboard.press('Escape')
  await expect(pannello).toBeHidden()
  await expect(richiamo).toBeFocused()
})

test('R6: un link non più attivo si dichiara, e restano estratto e date', async ({ page }) => {
  await finoAlDossier(page)
  await page.route('**/link', (rotta) => rotta.fulfill({ json: { url: 'https://esempio.invalid', stato: 'non_attivo' } }))
  await page.getByRole('button', { name: /^Open evidence/ }).first().click()
  const pannello = page.getByRole('dialog')
  await expect(pannello.getByText('This link no longer works.')).toBeVisible()
  await expect(pannello.locator('blockquote').first()).toBeVisible()
  await expect(pannello.getByText('Read on')).toBeVisible()
})

test('R4: un requisito sull\'età è rifiutato e spiegato, anche se lo aggiunge l\'utente', async ({ page }) => {
  await finoAllaConferma(page, 'Under 35 years old')
  const rifiutati = page.getByRole('region', { name: 'Not allowed' })
  await expect(rifiutati.getByText('Under 35 years old')).toBeVisible()
  await expect(rifiutati.getByText('This is about age.')).toBeVisible()

  await page.getByRole('button', { name: 'Add an essential requirement' }).click()
  await page.keyboard.type('Maximum age 30')
  await page.getByRole('button', { name: 'Confirm and search' }).click()
  const campo = page.locator('textarea[aria-invalid=true]')
  await expect(campo).toHaveValue('Maximum age 30')
  await expect(campo).toBeFocused()
  await expect(page.getByRole('listitem').filter({ has: campo }).getByText('This is about age.')).toBeVisible()
})

test('A12, R12: il dossier si riapre in meno di 3 secondi e chi è fuori ha un motivo', async ({ page }) => {
  await finoAlDossier(page)
  const inizio = Date.now()
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Comparison' })).toBeVisible()
  await expect(page.locator('.scheda-persona').first()).toBeVisible()
  expect(Date.now() - inizio).toBeLessThan(3000)

  await page.getByRole('link', { name: 'People left out' }).first().click()
  await expect(page.getByRole('heading', { name: 'People left out' })).toBeVisible()
  const righe = page.locator('tbody tr')
  await expect(righe.first()).toBeVisible()
  for (const motivo of await righe.locator('td:last-child').allInnerTexts()) expect(motivo.length).toBeGreaterThan(20)
  await page.getByRole('link', { name: 'Back to the dossier' }).click()
  await expect(page.getByRole('heading', { name: 'Comparison' })).toBeVisible()
})

test('R11: un\'unione probabile è segnalata in cima alla scheda, con gli indizi', async ({ page }) => {
  await finoAlDossier(page)
  const scheda = page.locator('.scheda-persona', { hasText: 'Probable match: check before making contact' }).first()
  await expect(scheda.getByText('Clues', { exact: true })).toBeVisible()
  await expect(scheda.getByRole('listitem').first()).toBeVisible()
})

test('senza password si vede solo l\'ingresso, e dopo si torna dove si voleva andare', async ({ page }, info) => {
  const base = info.config.metadata.chiusa as string
  await page.goto(`${base}/r/ricerca-inesistente`)
  await expect(page).toHaveURL(/\/accesso\?da=/)
  await page.getByLabel('Password').fill('sbagliata')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByText('That password is not correct.')).toBeVisible()
  await page.getByLabel('Password').fill('parola-demo')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'This search does not exist' })).toBeVisible()
  await expect(page).toHaveURL(/\/r\/ricerca-inesistente$/)

  // Con la password della demo il tipo di ricerca non si sceglie.
  await page.goto(`${base}/`)
  await expect(page.getByText('Demo search: up to 5 people examined, spending cap $5.')).toBeVisible()
  await expect(page.getByRole('radio')).toHaveCount(0)

  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByLabel('Password')).toBeVisible()
  await page.goto(`${base}/rimozione`)
  await expect(page.getByText('The contact is not configured yet.')).toBeVisible()
})

test('sul telefono nessuna pagina scorre di lato', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await finoAllaConferma(page)
  await senzaScorrere(page)
  await page.getByRole('button', { name: 'Confirm and search' }).click()
  await expect(page.getByRole('heading', { name: 'Comparison' })).toBeVisible({ timeout: 30_000 })
  await senzaScorrere(page)

  // Le frecce passano da una persona all'altra, senza fermarsi.
  const nomi = await page.locator('.scheda-persona h2').allInnerTexts()
  await page.getByRole('button', { name: 'Next' }).click()
  for (const nome of nomi.slice(0, 3)) {
    await page.getByRole('button', { name: 'Next' }).click()
    await expect(page.getByRole('heading', { level: 2, name: nome })).toBeInViewport()
    await expect(page.getByLabel('Go to').locator('option:checked')).toHaveText(new RegExp(`${nome}$`))
  }
  await page.getByRole('button', { name: /^Open evidence/ }).first().click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await senzaScorrere(page)
  for (const altra of ['/', '/rimozione', `${page.url().split(/[?#]/)[0]}?view=left-out`]) {
    await page.goto(altra)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await senzaScorrere(page)
  }
})
