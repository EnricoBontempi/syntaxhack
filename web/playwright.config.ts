import { existsSync, mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { defineConfig } from '@playwright/test'

const PREINSTALLATO = '/opt/pw-browsers/chromium'
const PORTA = 8032
const PORTA_CHIUSA = 8033 // lo stesso server, con le password

/** Il server vero, con modelli e fonti finti e una cartella di dati usa e getta. */
function server(porta: number, prima: string, env: Record<string, string>) {
  return {
    command: `${prima}uv run uvicorn --factory app.main:crea_app --port ${porta}`,
    cwd: '..',
    url: `http://127.0.0.1:${porta}/salute`,
    timeout: 90_000,
    reuseExistingServer: false,
    gracefulShutdown: { signal: 'SIGTERM' as const, timeout: 5000 },
    env: {
      LLM_MODO: 'finto', FONTI_MODO: 'finto',
      DATI_DIR: mkdtempSync(join(tmpdir(), 'talent-prova-')), ...env,
    },
  }
}

export default defineConfig({
  testDir: 'prove',
  outputDir: join(tmpdir(), 'talent-prova-esiti'),
  timeout: 45_000,
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: `http://127.0.0.1:${PORTA}`,
    trace: 'off',
    launchOptions: existsSync(PREINSTALLATO) ? { executablePath: PREINSTALLATO } : {},
  },
  metadata: { chiusa: `http://127.0.0.1:${PORTA_CHIUSA}` },
  webServer: [
    // Si prova sempre l'interfaccia appena compilata.
    server(PORTA, 'npm --prefix web run build && ', { SENZA_PASSWORD: '1' }),
    server(PORTA_CHIUSA, '', {
      SENZA_PASSWORD: '0', DEMO_PASSWORD: 'parola-demo', TEAM_PASSWORD: 'parola-team',
      SEGRETO_COOKIE: 'solo-per-le-prove-solo-per-le-prove-solo',
    }),
  ],
})
