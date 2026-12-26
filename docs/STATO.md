# Stato dei lavori

Una sessione nuova riparte da qui. Regole: `CLAUDE.md`. Contratto: `docs/CONTRACT.md`. Piano: `docs/ROADMAP.md`.

## Come si lavora adesso

- Ramo di lavoro: `t1-fondamenta`. Si unisce in `main` solo con test verdi.
- Senza chiavi si usa `LLM_MODO=coda`: ogni chiamata ai modelli diventa un file in `data/coda/richieste/`, e un agente esterno risponde con `scripts/coda.py`. I costi così sono stime, non spesa.
- Ricerche vere da riga di comando: `scripts/cerca.py`. Dati e dossier in `data/`, mai in Git.
- Comandi utili in fondo.

## Fatto

| Tappa | Stato | Provato come |
|---|---|---|
| T0 | Fonti vere controllate: OpenAlex e HAL rispondono, theses.fr spesso no | Vero |
| T1 | Fondamenta, registro della spesa, client dei modelli, fonti, grafo con ripresa | Dati finti e processo ucciso in 10 punti |
| T2-T4 | Requisiti, fonti, unione, scrematura, scambi con lo scettico, dossier, API | Dati finti; ricerche vere in corso |
| T5 | Interfaccia in inglese | In corso |
| T6 | Accesso, rimozione, scadenza, Docker, Fly.io | Dati finti; la messa online aspetta le credenziali |
| T7 | Accettazione, README, consegna | Da fare |

## Da aggiungere

In ordine di importanza.

| Cosa manca | Dove metterlo | Cosa sblocca | Come provarlo |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | `.env` in locale, `fly secrets set` online | Ricerche senza aiuto esterno, costi e tempi veri | `uv run python scripts/prova_pagata.py modelli` (meno di 0,05 $) |
| Account e credenziali Fly.io | `fly auth login` sul vostro computer | Demo online con password | `docs/MESSA_ONLINE.md` |
| `OPENALEX_API_KEY` (gratuita) | Come sopra | Quota più alta e testo completo dei paper aperti | `uv run python scripts/prova_pagata.py fonti` |
| Contatto per le rimozioni | `CONTATTO_RIMOZIONE` | Pagina di rimozione completa | Aprire `/rimozione` |
| 5 nomi attesi per ruolo | `data/attesi/RUOLO.txt`: prima riga il titolo esatto della ricerca, poi un nome per riga | Misura A2 (copertura) | `uv run python scripts/accettazione.py` |
| Giudizio del team sui candidati | Schede in `data/accettazione/` | Misure A1, A4, A5 fatte da persone | Come sopra |
| Controllo dell'esperto di fusione | `scripts/pronte.py segna ID --nota ""` | Toglie l'avviso "not reviewed by a domain expert" | Pagina iniziale |

## Decisioni prese e perché

Le differenze dalla roadmap sono spiegate in `docs/ROADMAP.md`, sezione 0.

## Limiti dei permessi incontrati

- Un comando che elencava le variabili d'ambiente in cerca di chiavi è stato bloccato: non è stato ripetuto. Le chiavi risultano assenti.

## Comandi

```bash
uv sync
```

```bash
uv run pytest -q -n auto
```

```bash
uv run ruff check . && uv run python scripts/controlla_repo.py
```

```bash
SENZA_PASSWORD=1 uv run uvicorn --factory app.main:crea_app --port 8000
```
