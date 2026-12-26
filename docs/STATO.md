# Stato dei lavori

Una sessione nuova riparte da qui. Regole: `CLAUDE.md`. Contratto: `docs/CONTRACT.md`. Piano: `docs/ROADMAP.md`.

## Come si lavora adesso

- Si parte da `main`. Ogni lavoro su un ramo nuovo, unito solo con test verdi.
- Senza chiavi si usa `LLM_MODO=coda`: ogni chiamata ai modelli diventa un file in `data/coda/richieste/`, e un agente esterno risponde con `scripts/coda.py`. I costi così sono stime, non spesa.
- Ricerche vere da riga di comando: `scripts/cerca.py`. Dati e dossier in `data/`, mai in Git.
- Comandi utili in fondo.

## Fatto

| Tappa | Stato | Provato come |
|---|---|---|
| T0 | Fonti vere controllate: OpenAlex e HAL rispondono, theses.fr spesso no | Vero |
| T1 | Fondamenta, registro della spesa, client dei modelli, fonti, grafo con ripresa | Dati finti e processo ucciso in 10 punti. Il client verso l'API a pagamento: solo con risposte finte |
| T2-T4 | Requisiti, fonti, unione, scrematura, scambi con lo scettico, dossier, API | Ricerche vere su 4 ruoli, con agenti esterni al posto dell'API dei modelli |
| T5 | Interfaccia in inglese | Browser vero, computer e telefono, con dossier veri |
| T6 | Accesso, rimozione, scadenza, Docker, Fly.io | Immagine costruita e avviata. Messa online mai provata: mancano le credenziali |
| T7 | Accettazione, README, testo di consegna | `docs/ACCETTAZIONE.md`. Video e invio restano al team |
| Prodotto | 26 dic: interfaccia rifatta in quattro passi, attività degli agenti dal vivo, valutazioni personali, storico, demo accanto al vero, avvii senza doppioni | 242 prove Python e 16 nel browser, schermate a 1440, 768 e 390 px. Solo con dati inventati: mai provata con una ricerca vera a pagamento |

Ogni parte importante è stata controllata da agenti che non l'avevano scritta: due revisioni del codice (36 difetti, tutti corretti con un test) e un giudizio dei candidati per ruolo.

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

## Incompleto

Lavoro chiuso il 26 dicembre 2026 su richiesta del team, con un ultimo giro interrotto.

- **Qualità sotto la soglia.** 19 candidati su 40 da contattare secondo giudici AI: 48%, contro il 70% di A1. Numeri nel README.
- **Due modifiche senza prova su una ricerca vera:** l'ente delle tesi preso dall'archivio che le ospita (`_ente_della_tesi` in `app/fonti/openalex.py`) e il nuovo ordine della lista (`chiave` in `app/agenti/scrematura.py`). Hanno i test. L'ordine è stato confrontato solo sulle risposte archiviate, cioè sugli stessi casi usati per sceglierlo. Le due ricerche che dovevano provarle, turbomacchine e Lattice Boltzmann, sono state fermate a scrematura e lettura. Per ripeterle: `scripts/cerca.py nuova`.
- **Dossier di turbomacchine e fusione:** fatti prima della regola unica sul dottorato.
- **Mai provati:** API Anthropic a pagamento, chiave OpenAlex, messa online su Fly.io.
- **Immagine Docker:** costruita e avviata prima delle ultime modifiche al codice, non dopo.

## Per chi lavora sull'interfaccia

- Codice in `web/src/`: pagine in `pagine/`, pezzi comuni in `componenti/`, tipi delle risposte in `tipi.ts`, chiamate in `api.ts`.
- Le API stanno in `app/api/`. Con `SENZA_PASSWORD=1` e senza chiavi il server usa persone inventate: basta per costruire e provare ogni pagina.
- Le pagine: `Nuova`, `Ricerca` (cornice e passi), `Testo`, `Requisiti`, `Corsa`, `Risultati`, `Candidato`, `Escluse`, `Sistema`. Gli stati degli agenti li ricostruisce `app/osserva.py` dagli eventi registrati; le frasi del registro stanno in `web/src/eventi.ts`.
- Durante lo sviluppo: server sulla porta 8000, poi `cd web && npm run dev`. Prove nel browser: `npm run build && npm run prova`.
- Cosa hanno chiesto i giudici: nel dossier stampato mancano alcune riserve dello scettico che nei dati ci sono, e molti pari al primo posto si leggono male.

## Migliorie possibili, dalla più utile

1. Esaminare tutta la lista di 20 e poi scegliere i 10 migliori. Il contratto oggi si ferma ai primi 10 se almeno 5 sono validi. Costa circa il doppio. Lo hanno chiesto due giudici su quattro. È una scelta del team.
2. Tenere conto del luogo del lavoro e dell'anzianità, con dati pubblici e dichiarati nel dossier.
3. Unire i profili che l'archivio ha spezzato in due per la stessa persona.
4. Far controllare allo scettico anche i requisiti secondari: lì si concentrano gli errori rimasti.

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
