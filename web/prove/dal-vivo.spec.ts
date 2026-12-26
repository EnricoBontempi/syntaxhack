import { expect, test, type Page, type TestInfo } from '@playwright/test'

/** La ricerca mentre lavora e quando qualcosa va storto: un server lento o guasto a comando. */

const nodo = (page: Page, nome: string) => page.getByRole('group', { name: 'Agents', exact: true }).getByRole('button', { name: nome })

async function avvia(page: Page, info: TestInfo, scenario: string, titolo: string): Promise<void> {
  const base = info.config.metadata.scenari as string
  // I requisiti si leggono in fretta; lo scenario comincia con la ricerca.
  await page.request.post(`${base}/api/prove/normale`)
  await page.goto(`${base}/new?demo=1`)
  await page.getByLabel('Role title').fill(titolo)
  await page.getByRole('button', { name: 'Read the requirements' }).click()
  await expect(page.getByRole('heading', { name: 'Confirm the requirements' })).toBeVisible()
  await page.request.post(`${base}/api/prove/${scenario}`)
  await page.getByRole('button', { name: 'Confirm and search' }).click()
}

test('dal vivo: stati, agente, messaggi, cambio pagina, ricaricamento e linea caduta', async ({ page, context }, info) => {
  await avvia(page, info, 'lento', 'Dal vivo')
  await expect(nodo(page, 'Writing')).toContainText('Not started')
  await expect(nodo(page, 'Competence')).toHaveAttribute('data-stato', 'attivo', { timeout: 20_000 })
  await expect(page.getByText('In progress').first()).toBeVisible()

  await nodo(page, 'Competence').click()
  const pannello = page.getByRole('dialog')
  await expect(pannello.getByText('Working on')).toBeVisible()
  await expect(pannello.getByText(/Checking requirements/i).first()).toBeVisible()
  await page.keyboard.press('Escape')

  // Si cambia pagina: la ricerca è tra quelle in corso, e tornando c'è ancora tutto.
  await page.getByRole('link', { name: 'Searches', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Running now' })).toBeVisible()
  await page.getByRole('link', { name: /Dal vivo/ }).first().click()
  await expect(page).toHaveURL(/\/run$/)
  await page.reload()
  await expect(nodo(page, 'Papers')).toContainText('done')
  await expect(page.getByText('people on the shortlist').first()).toBeVisible()

  // La linea cade e torna: lo si dice, e gli eventi persi si recuperano.
  await context.setOffline(true)
  await page.evaluate(() => window.dispatchEvent(new Event('offline')))
  await expect(page.getByText(/Live updates paused/)).toBeVisible({ timeout: 15_000 })
  await context.setOffline(false)
  await expect(page.getByText(/Live updates paused/)).toBeHidden({ timeout: 15_000 })

  await expect(page.getByRole('heading', { name: 'The dossier is ready' })).toBeVisible({ timeout: 30_000 })
  await page.getByRole('tab', { name: /Exchanges/ }).click()
  await expect(page.getByRole('tabpanel').getByText('Only one publication supports this.').first()).toBeVisible()
  await expect(page.getByRole('tabpanel').getByText('Settled').first()).toBeVisible()
})

test('fermare: niente doppioni, chiede conferma, si ferma davvero e tiene ciò che c\'è', async ({ page, context }, info) => {
  await avvia(page, info, 'lento', 'Da fermare')
  await expect(nodo(page, 'Competence')).toHaveAttribute('data-stato', 'attivo', { timeout: 20_000 })

  // La stessa ricerca, mentre lavora, non riparte per sbaglio.
  const altra = await context.newPage()
  await altra.goto(`${info.config.metadata.scenari as string}/new?demo=1`)
  await altra.getByLabel('Role title').fill('Da fermare')
  await altra.getByRole('button', { name: 'Read the requirements' }).click()
  await expect(altra.getByText('This search is already running.')).toBeVisible()
  await altra.getByRole('link', { name: 'Open the running search' }).click()
  await expect(altra).toHaveURL(new RegExp(`${new URL(page.url()).pathname}$`))
  await altra.close()

  await page.getByRole('button', { name: 'Stop the search' }).click()
  await page.getByRole('button', { name: 'Keep going' }).click()
  await page.getByRole('button', { name: 'Stop the search' }).click()
  await page.getByRole('button', { name: 'Stop now' }).click()
  await expect(page.getByRole('heading', { name: 'A partial dossier is ready' })).toBeVisible({ timeout: 25_000 })
  await expect(page.getByText('Partial', { exact: true }).first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Stop the search' })).toHaveCount(0)
  await page.getByRole('link', { name: 'View results' }).click()
  await expect(page.getByRole('heading', { name: 'Limits' })).toBeVisible()
})

test('nessun risultato: si dice perché e cosa si può fare', async ({ page }, info) => {
  await avvia(page, info, 'nessuno', 'Senza risultati')
  await page.getByRole('link', { name: 'View results' }).click({ timeout: 30_000 })
  await expect(page.getByRole('heading', { name: 'Nobody met the threshold' })).toBeVisible()
  await page.getByRole('link', { name: 'Adjust the brief and search again' }).click()
  await expect(page.getByLabel('Role title')).toHaveValue('Senza risultati')
})

test('una fonte non risponde: il risultato è parziale e dice quale', async ({ page }, info) => {
  await avvia(page, info, 'senza_paper', 'Una fonte ferma')
  await expect(page.getByRole('heading', { name: 'A partial dossier is ready' })).toBeVisible({ timeout: 30_000 })
  await page.getByRole('tab', { name: 'Sources' }).click()
  await expect(page.getByRole('tabpanel').getByText(/Not answering|Partly answering/).first()).toBeVisible()
  await page.getByRole('link', { name: 'View results' }).click()
  await expect(page.getByText(/did not answer/).first()).toBeVisible()
})

test('nessuna fonte risponde: è un fallimento, non un risultato vuoto', async ({ page }, info) => {
  await avvia(page, info, 'senza_fonti', 'Tutte le fonti ferme')
  await expect(page.getByRole('heading', { level: 1, name: /source/i })).toBeVisible({ timeout: 30_000 })
  await expect(nodo(page, 'Papers')).toContainText('Archives did not answer')
  await expect(page.getByRole('link', { name: 'Results' })).toHaveCount(0)
})

test('un guasto si dichiara e si riprende da dove era', async ({ page }, info) => {
  await avvia(page, info, 'guasto', 'Con un guasto')
  await expect(nodo(page, 'Shortlist')).toContainText('Not completed', { timeout: 30_000 })
  const riprendi = page.getByRole('button', { name: /Resume/ })
  await expect(riprendi).toBeVisible({ timeout: 30_000 })
  await page.request.post(`${info.config.metadata.scenari as string}/api/prove/normale`)
  await riprendi.click()
  await expect(page.getByRole('heading', { name: 'The dossier is ready' })).toBeVisible({ timeout: 30_000 })
})
