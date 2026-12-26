import { existsSync, mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { defineConfig } from '@playwright/test'

const PREINSTALLATO = '/opt/pw-browsers/chromium'
const PORTA = 8032
const PORTA_CHIUSA = 8033 // lo stesso server, con le password
const PORTA_SCENARI = 8034 // lento o guasto a comando

/** Il server vero, con modelli e fonti finti e una cartella di dati usa e getta. */
function server(porta: number, prima: string, env: Record<string, string>, app = 'app.main:crea_app') {
  return {
    command: `${prima}uv run uvicorn --factory ${app} --port ${porta}`,
    cwd: '..',
    url: `http://127.0.0.1:${porta}/salute`,
    timeout: 90_000,
    reuseExistingServer: false,
    gracefulShutdown: { signal: 'SIGTERM' as const, timeout: 5000 },
    env: {
      LLM_MODO: 'finto', FONTI_MODO: 'finto', RITMO_DEMO: '0',
      DATI_DIR: mkdtempSync(join(tmpdir(), 'talent-prova-')), ...env,
    },
  }
}

export default defineConfig({
  testDir: 'prove',
  outputDir: join(tmpdir(), 'talent-prova-esiti'),
  timeout: 45_000,
  workers: 2, // i due file usano server diversi; dentro un file si va in ordine
  reporter: 'list',
  use: {
    baseURL: `http://127.0.0.1:${PORTA}`,
    trace: 'off',
    launchOptions: existsSync(PREINSTALLATO) ? { executablePath: PREINSTALLATO } : {},
  },
  metadata: { chiusa: `http://127.0.0.1:${PORTA_CHIUSA}`, scenari: `http://127.0.0.1:${PORTA_SCENARI}` },
  webServer: [
    // Si prova sempre l'interfaccia appena compilata.
    server(PORTA, 'npm --prefix web run build && ', { SENZA_PASSWORD: '1' }),
    server(PORTA_CHIUSA, '', {
      SENZA_PASSWORD: '0', DEMO_PASSWORD: 'parola-demo', TEAM_PASSWORD: 'parola-team',
      SEGRETO_COOKIE: 'solo-per-le-prove-solo-per-le-prove-solo',
    }),
    server(PORTA_SCENARI, '', { SENZA_PASSWORD: '1' }, 'tests.server_prove:crea'),
  ],
})
