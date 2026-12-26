import { expect, test, type Page } from '@playwright/test'

/** Dalla job description alla prova, con modelli e fonti finti. Tutte le persone sono inventate. */

const DATA = /\d{1,2} \w+ 20\d\d/
let conta = 0

/** Ogni prova ha un titolo suo: due ricerche uguali insieme verrebbero fermate. */
async function compila(page: Page, base = '', aggiunta = ''): Promise<void> {
  await page.goto(`${base}/new`)
  await page.getByRole('button', { name: 'Use a sample' }).click()
  const testo = page.getByLabel('Job description')
  await expect(testo).toHaveValue(/large-eddy simulation/)
  await page.getByLabel('Role title').fill(`CFD Engineer ${Date.now()}-${conta++}`)
  if (aggiunta) await testo.fill((await testo.inputValue()).replace('- Validation', `- ${aggiunta}\n- Validation`))
}

async function finoAllaConferma(page: Page, base = '', aggiunta = ''): Promise<void> {
  await compila(page, base, aggiunta)
  await page.getByRole('button', { name: 'Read the requirements' }).click()
  await expect(page.getByRole('heading', { name: 'Confirm the requirements' })).toBeVisible()
}

async function finoAlLavoro(page: Page, base = ''): Promise<void> {
  await finoAllaConferma(page, base)
  await page.getByRole('button', { name: 'Confirm and search' }).click()
  await expect(page).toHaveURL(/\/run$/)
}

async function finoAiRisultati(page: Page, base = ''): Promise<void> {
  await finoAlLavoro(page, base)
  await page.getByRole('link', { name: 'View results' }).click({ timeout: 30_000 })
  await expect(page.getByRole('heading', { name: 'Limits' })).toBeVisible()
}

const senzaScorrere = async (page: Page) =>
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0)

test('R1, R6: dalla job description alla prova, in due clic', async ({ page }) => {
  await finoAllaConferma(page)
  await expect(page.getByRole('heading', { name: 'Papers and theses suit this role' })).toBeVisible()
  await expect(page.getByText('This demo costs nothing.')).toBeVisible()
  await page.getByRole('button', { name: 'Confirm and search' }).click()
  await page.getByRole('link', { name: 'View results' }).click({ timeout: 30_000 })
  await expect(page).toHaveURL(/\/results$/)
  await expect(page.getByRole('heading', { name: '5 people with evidence' })).toBeVisible()

  // Primo clic: la persona. Secondo clic: la prova.
  await page.locator('.scheda-persona').first().getByRole('link').click()
  const richiamo = page.locator('[data-requisito]').first().getByRole('button', { name: /^Open evidence/ }).first()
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
  await finoAiRisultati(page)
  await page.route('**/link', (rotta) => rotta.fulfill({ json: { url: 'https://esempio.invalid', stato: 'non_attivo' } }))
  await page.getByRole('button', { name: 'Compare' }).click()
  await page.getByRole('button', { name: /^Open evidence/ }).first().click()
  const pannello = page.getByRole('dialog')
  await expect(pannello.getByText('This link no longer works.')).toBeVisible()
  await expect(pannello.locator('blockquote').first()).toBeVisible()
  await expect(pannello.getByText('Read on')).toBeVisible()
})

test('R4: un requisito sull\'età è rifiutato e spiegato, anche se lo aggiunge l\'utente', async ({ page }) => {
  await finoAllaConferma(page, '', 'Under 35 years old')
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
  await finoAiRisultati(page)
  const inizio = Date.now()
  await page.reload()
  await expect(page.locator('.scheda-persona').first()).toBeVisible()
  expect(Date.now() - inizio).toBeLessThan(3000)

  await page.getByRole('link', { name: 'People left out' }).first().click()
  await expect(page.getByRole('heading', { name: 'People left out' })).toBeVisible()
  const righe = page.locator('tbody tr')
  await expect(righe.first()).toBeVisible()
  for (const motivo of await righe.locator('td:last-child').allInnerTexts()) expect(motivo.length).toBeGreaterThan(20)
  await page.getByRole('link', { name: 'Back to results' }).click()
  await expect(page.locator('.scheda-persona').first()).toBeVisible()
})

test('R11: un\'unione probabile è segnalata in lista e in cima alla scheda, con gli indizi', async ({ page }) => {
  await finoAiRisultati(page)
  await page.locator('.scheda-persona', { hasText: 'Probable match' }).first().getByRole('link').click()
  const scheda = page.getByRole('article')
  await expect(scheda.getByText('Probable match: check before making contact').first()).toBeVisible()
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
  await page.goto(`${base}/new`)
  await expect(page.getByText('Quick: up to 5 people examined.')).toBeVisible()
  await expect(page.getByRole('radio', { name: 'Full' })).toHaveCount(0)

  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByLabel('Password')).toBeVisible()
  await page.goto(`${base}/rimozione`)
  await expect(page.getByText('The contact is not configured yet.')).toBeVisible()
})

test('un testo che non basta si spiega, il vero resta spento e dice cosa manca', async ({ page }) => {
  await page.goto('/new')
  await page.getByLabel('Job description').fill('Troppo corto')
  await page.getByRole('button', { name: 'Read the requirements' }).click()
  await expect(page.getByText('Write the role, in at least 3 characters.')).toBeVisible()
  await expect(page.getByText(/Paste at least 80 characters/)).toBeVisible()
  await expect(page.getByLabel('Role title')).toBeFocused()
  await expect(page).toHaveURL(/\/new$/)

  await expect(page.getByRole('radio', { name: /^Real/ })).toBeDisabled()
  await page.getByText('Why real sources are not available').click()
  await expect(page.getByText('ANTHROPIC_API_KEY')).toBeVisible()
  // La bozza sopravvive a un ricaricamento.
  await page.reload()
  await expect(page.getByLabel('Job description')).toHaveValue('Troppo corto')
})

test('un doppio clic fa partire una ricerca sola', async ({ page }) => {
  const partite: number[] = []
  page.on('response', (r) => { if (r.request().method() === 'POST' && r.url().endsWith('/api/ricerche')) partite.push(r.status()) })
  await compila(page)
  await page.getByRole('button', { name: 'Read the requirements' }).dblclick()
  await expect(page.getByRole('heading', { name: 'Confirm the requirements' })).toBeVisible()
  expect(partite).toHaveLength(1)
})

test('sul risultato si filtra, si confronta, si annota; tutto si ritrova riaprendo dallo storico', async ({ page }) => {
  await finoAiRisultati(page)
  const titolo = await page.locator('.colonna > div > p').first().innerText()
  await page.getByLabel('Find').fill('mario')
  await expect(page.locator('.scheda-persona')).toHaveCount(1)
  await page.getByLabel('Find').fill('nessuno così')
  await expect(page.getByText('Nobody matches these filters.')).toBeVisible()
  await page.getByRole('button', { name: 'Clear the filters' }).click()
  await expect(page.locator('.scheda-persona')).toHaveCount(5)
  await page.getByRole('button', { name: 'Compare' }).click()
  await expect(page.getByRole('region', { name: 'Comparison' })).toBeVisible()
  await page.getByRole('button', { name: 'List' }).click()

  await page.locator('.scheda-persona').first().getByRole('link').click()
  await page.getByRole('radio', { name: 'Worth contacting' }).check()
  await page.getByLabel('Notes').fill('Read the thesis: solid on GPU solvers.')
  await page.locator('[data-requisito]').first().getByRole('button', { name: 'Disagree' }).click()
  await expect(page.getByText('Saved', { exact: true })).toBeVisible()
  // Una nota che tocca ciò che non deve pesare viene segnalata, non cancellata.
  await page.getByLabel('Notes').fill('Seems over 50 years old.')
  await expect(page.getByText(/That must not weigh on the choice/)).toBeVisible()
  await page.getByLabel('Notes').fill('Read the thesis: solid on GPU solvers.')
  // Si esce subito: la scrittura in sospeso parte lo stesso.
  await page.getByRole('link', { name: 'Back to results' }).click()
  await expect(page.locator('.scheda-persona').first().getByText('Worth contacting')).toBeVisible()

  await page.goto('/')
  await page.getByPlaceholder('Find by role title').fill(titolo)
  await page.getByRole('link', { name: titolo }).click()
  await page.locator('.scheda-persona').first().getByRole('link').click()
  await expect(page.getByRole('radio', { name: 'Worth contacting' })).toBeChecked()
  await expect(page.getByLabel('Notes')).toHaveValue('Read the thesis: solid on GPU solvers.')
  await expect(page.locator('[data-requisito]').first().getByRole('button', { name: 'Disagree' })).toHaveAttribute('aria-pressed', 'true')

  // Le valutazioni entrano nell'esportazione solo se richieste.
  await page.getByRole('link', { name: 'Back to results' }).click()
  const scarica = async (nome: string) => (await page.request.get((await page.getByRole('link', { name: nome }).getAttribute('href'))!)).text()
  expect(await scarica('Markdown')).not.toContain('solid on GPU solvers')
  await page.getByRole('checkbox').check()
  expect(await scarica('Markdown')).toContain('solid on GPU solvers')
  expect(await scarica('CSV')).toContain('solid on GPU solvers')
})

test('sul telefono nessuna pagina scorre di lato', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/new')
  await senzaScorrere(page)
  await finoAllaConferma(page)
  await senzaScorrere(page)
  await page.getByRole('button', { name: 'Confirm and search' }).click()
  await page.getByRole('link', { name: 'View results' }).waitFor({ timeout: 30_000 })
  await senzaScorrere(page)
  await page.getByRole('list', { name: 'Agents' }).getByRole('button', { name: /Skeptic/ }).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await senzaScorrere(page)
  await page.keyboard.press('Escape')
  await page.getByRole('link', { name: 'View results' }).click()
  await page.getByRole('button', { name: 'Compare' }).click()
  await senzaScorrere(page)
  await page.getByRole('button', { name: 'List' }).click()

  // Dalla scheda si passa alla persona dopo.
  const nomi = await page.locator('.scheda-persona h3').allInnerTexts()
  await page.locator('.scheda-persona').first().getByRole('link').click()
  for (const nome of nomi.slice(1, 3)) {
    await page.getByRole('link', { name: `Next: ${nome}` }).click()
    await expect(page.getByRole('heading', { level: 1, name: nome })).toBeInViewport()
  }
  await page.getByRole('button', { name: /^Open evidence/ }).first().click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await senzaScorrere(page)
  const ricerca = page.url().match(/\/r\/[^/]+/)![0]
  for (const altra of ['/', '/system', '/rimozione', `${ricerca}/results/left-out`, `${ricerca}/brief`]) {
    await page.goto(altra)
    await expect(page.getByRole('heading').first()).toBeVisible()
    await senzaScorrere(page)
  }
})
