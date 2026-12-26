# Roadmap tecnica

Versione 1, 26 dicembre 2026. Applica la versione 2 del [contratto](CONTRACT.md). Se le due cose non coincidono, vale il contratto.

**In breve.** 30 compiti in 8 tappe, dal 27 dicembre al 14 gennaio. Il 15, 16 e 17 gennaio restano liberi. Consegna entro il 17 gennaio 2027, ore 23. Una ricerca costa circa 3,30 $ con 10 persone e circa 7 $ nel caso più lungo: 20 persone, due scambi ognuna. Il tetto è 12 $. Prove a pagamento: circa 55 $ in tutto.

Prezzi, limiti e versioni vengono dalle pagine ufficiali, lette il 26 dicembre 2026. Le librerie sono recenti: prima di usarne una, leggi la sua documentazione, non andare a memoria.

**Cosa prepara il team, non l'agente**

| Cosa | Entro |
|---|---|
| Chiave gratuita OpenAlex (chiede di confermare un'email) | 27 dic, mattina |
| 3 job description CFD scritte da noi | 27 dic, mattina |
| Per ogni ruolo, 5 nomi adatti scritti **prima** di vedere i risultati, in `data/attesi/` (fuori da Git) | 27 dic, mattina |
| Chiave API Anthropic, con limite di spesa di 150 $ nella Console. Controllare di essere almeno al livello Start | 29 dic |
| Altre 2 job description CFD e una sulla fusione | 6 gen |
| Indirizzo per le rimozioni; account Fly.io con carta; `flyctl` installato; 5 $ di credito OpenAlex | 10 gen |
| Una persona esperta di fusione che controlli la demo | 12 gen |

## 0. Cambi fatti durante i lavori

Decisi costruendo e provando. Dove questa tabella e il resto del documento non coincidono, vale la tabella.

| Cambio | Perché |
|---|---|
| Le tesi discusse arrivano da OpenAlex e HAL. theses.fr serve solo per quelle in corso, con 60 secondi al massimo | theses.fr risponde circa una volta su tre. HAL non chiede una chiave e dà relatore, ente e riassunto |
| Ordine: fonti, unione, lettura, scrematura. Haiku legge solo i 120 profili migliori | Leggere migliaia di lavori prima di unirli costa di più e non migliora la scelta |
| Oltre a una ricerca per requisito, una per ogni coppia di requisiti indispensabili | Trova chi unisce due competenze nello stesso lavoro: sono i candidati migliori |
| Il campo del ruolo vale in ogni interrogazione e in ogni confronto di termini | Alla prima ricerca vera "GPU" e "validation" portavano nella lista persone di altri settori |
| I 120 profili si scelgono con un peso: requisiti rari, firma principale, competenze insieme nello stesso lavoro, quota di lavori nel campo | Contare i requisiti toccati premiava chi ha molti lavori generici. Il peso non compare nel dossier e non ordina i candidati |
| La lista di 20 si ordina per requisiti dimostrati di persona, poi per numero di lavori che li dimostrano, poi per peso | Confrontati sei ordini sui giudizi di 40 candidati: questo porta più in alto le persone da contattare in tutti e quattro i ruoli |
| Una tesi senza ente prende quello dell'archivio universitario che la ospita. Gli archivi comuni a più università non contano | Quasi una tesi OpenAlex su quattro non indica l'ente, e senza ente restava separata dai paper del suo autore |
| Dottorato: una regola sola, scritta nel prompt | A parità di dati, persone diverse ricevevano esiti diversi e questo cambiava la classifica |
| Avviso quando il profilo dell'archivio mescola più persone | Capita con nomi comuni: chi contatta deve saperlo |
| L'avviso "persone inventate" segue la ricerca, non il server | Un dossier vero aperto su un server dimostrativo non deve sembrare finto |
| Tesi trovate da un paper, e paper trovati da una tesi, con id o nome. L'attribuzione resta alla regola di unione | Più prove per persona, nessuna unione in più per il solo nome |
| Unione più prudente: due candidati per la stessa tesi, o due profili di paper con indizi comuni a molti omonimi, restano separati e segnalati | Un'unione certa sbagliata è il difetto più grave |
| Testo completo da arXiv in HTML, senza chiave. OpenAlex XML quando c'è la chiave | Lo scettico può chiedere prove anche senza chiave |
| Gli indizi di mobilità li calcola il codice dalle date | Sono fatti con una data: un modello può solo sbagliarli |
| Persone inventate in `app/finto/`, non in `tests/` | Servono anche alla modalità finta del prodotto |
| `LLM_MODO=coda`: ogni chiamata diventa un file e risponde un agente esterno | Prova il prodotto su fonti vere anche senza chiave API |
| Quote iniziali delle fonti: 0,35 $ e 0,20 $ invece di 0,25 $ e 0,15 $ | Le ricerche a coppie costano qualche centesimo in più. Il tetto per agente non cambia |
| Gli eventi per l'interfaccia stanno in una tabella | Dopo una riconnessione o un riavvio non si perde nulla |

## 1. Scelte tecniche

| Voce | Scelta | Perché |
|---|---|---|
| Linguaggio | Python 3.13 per il server, TypeScript per l'interfaccia | LangGraph e i pezzi di Lazarus sono in Python |
| Flusso | LangGraph 1.3.6, checkpoint su SQLite 3.2.0 | Lo chiede R24. Provato: processo ucciso a metà, ripresa riuscita, 144 chiamate su 144 mai ripetute |
| Chiamate ai modelli | SDK ufficiale `anthropic` 2.25.0, senza LangChain | Meno strati: il consumo si legge sempre e gli errori sono espliciti |
| Database | SQLite (WAL), due file: `app.db` per i contenuti, `checkpoints.db` per il flusso | Un processo e una macchina: nessun servizio da gestire |
| Server | FastAPI 0.168.5 con uvicorn 0.58.0, un solo processo | Ha già l'invio di eventi dal vivo e serve i file dell'interfaccia |
| Interfaccia | React 19 + Vite 8 + Tailwind 4, file statici serviti da FastAPI | Curata, si apre subito, una sola messa online. Nessuna libreria di componenti |
| Hosting | Fly.io, Francoforte: 1 macchina `shared-cpu-1x` da 1 GB e disco da 3 GB, circa 8,20 $ al mese | Regge ricerche da 45 minuti, ha disco e HTTPS. Una sola macchina: accettiamo una breve pausa in caso di guasto |
| Pacchetti e test | `uv`, `npm`, `pytest`, `respx`, un test Playwright | Versioni bloccate, prove senza rete |

Altre versioni: pydantic 2.14.4, httpx 0.29.0, aiosqlite 0.22.1, pytest 9.2.0, pytest-asyncio 1.5.0, respx 0.23.1, ruff 0.17.8, tzdata, Node 22, react-router 8.5.5, `@vitejs/plugin-react` 6.4.0, `@tailwindcss/vite` 4.3.5, TypeScript 7.1.2, `@playwright/test` 1.66.1.

### Modelli

| Agente | Modello e effort | Costo atteso, 10 persone | Tetto per ricerca | Perché |
|---|---|---|---|---|
| Requisiti | Sonnet 5.6, medium | 0,04 $ | 0,20 $ | Un errore qui rovina tutta la ricerca |
| Fonte: paper | Haiku 5.5, low | 0,33 $ | 1,00 $ | Legge molti testi, trova estratti; il codice li verifica |
| Fonte: tesi | Haiku 5.5, low | 0,12 $ | 0,50 $ | Come sopra |
| Unione profili | Nessuno: regole in codice | 0 $ | 0 $ | Confronti esatti: un modello aggiungerebbe errori |
| Scrematura | Haiku 5.5, medium | 0,05 $ | 0,30 $ | Centinaia di profili brevi |
| Competenza | Sonnet 5.6, medium | 0,96 $ | 3,40 $ | Giudizio sulle prove |
| Percorso | Sonnet 5.6, low | 0,57 $ | 1,80 $ | Ricostruzione semplice |
| Scettico | Sonnet 5.6, medium | 0,97 $ | 3,80 $ | Opus 5.6 costa il doppio: i tetti supererebbero i 12 $ |
| Redazione | Sonnet 5.6, low | 0,24 $ | 1,00 $ | Solo testo breve; il resto lo compone il codice |
| **Totale** | | **3,28 $** | **12,00 $** | |

Prezzi per milione di token, ingresso e uscita: Sonnet 5.6 (`claude-sonnet-5-6`) 2 $ e 10 $; scrittura in cache 2,50 $, lettura 0,10 $. Haiku 5.5 (`claude-haiku-5-5`) 0,10 $ e 0,50 $; scrittura 0,125 $, lettura 0,01 $; oltre 100.000 token di prompt costa 5 volte tanto. I costi attesi sono stime: si misurano in T4.

Nessun modello di ripiego automatico: cambierebbe costo e comportamento. Un rifiuto del modello vale turno non svolto.

Documentazione: [grafo](https://docs.langchain.com/oss/python/langgraph/graph-api), [interruzioni](https://docs.langchain.com/oss/python/langgraph/interrupts), [checkpoint](https://docs.langchain.com/oss/python/langgraph/checkpointers), [eventi](https://docs.langchain.com/oss/python/langgraph/streaming), [prezzi Claude](https://platform.claude.com/docs/en/about-claude/pricing), [output strutturati](https://platform.claude.com/docs/en/build-with-claude/structured-outputs), [cache dei prompt](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), [eventi in FastAPI](https://fastapi.tiangolo.com/tutorial/server-sent-events/), [interfaccia in FastAPI](https://fastapi.tiangolo.com/tutorial/frontend/), [prezzi Fly.io](https://fly.io/docs/about/pricing/), [configurazione Fly.io](https://fly.io/docs/reference/configuration/).

## 2. Fonti

### Scelta

- **Paper: OpenAlex.** Tutti i settori, riassunti, enti, autori, finanziamenti, dati liberi (CC0).
- **Tesi: OpenAlex** (`type:dissertation`), perché copre molti paesi. In più **theses.fr** per la Francia, perché dà il relatore e le tesi in corso.
- **Testo completo: OpenAlex**, in XML. Si apre solo per rispondere allo scettico.

### Cosa restituiscono davvero

Prove del 26 dicembre, lavori dal 2019 al 2026. Percentuali sui primi 100 risultati letti.

| Ricerca su OpenAlex | Lavori | Riassunto | Id autore | ORCID sul lavoro | Ente |
|---|---|---|---|---|---|
| Paper: LES con modelli di parete | 993 | 84% | 98% | 27% | 83% |
| Paper: solver CFD su GPU | 574 | 74% | 93% | 30% | 93% |
| Paper: combustione di idrogeno, LES | 610 | 69% | 98% | 35% | 94% |
| Paper: fusione, plasma di bordo | 119 | 95% | 97% | 63% | 96% |
| Tesi: LES e turbolenza | 776 | 96% | 83% | 8% | 85% |
| Tesi: CFD su GPU | 124 | 100% | 77% | 5% | 76% |
| Tesi: combustione, LES | 299 | 93% | 84% | 22% | 86% |
| Tesi: fusione, plasma | 214 | 97% | 80% | 11% | 85% |

- **theses.fr:** 241 tesi su LES, 95 su combustione e LES, 42 sui tokamak (8 in corso), solo 8 su CFD e GPU. Relatore sempre presente. Riassunto in inglese e francese in 6 dettagli su 6.
- **Testo completo XML:** esiste per il 35% dei paper LES, il 46% dei paper CFD su GPU, il 39% delle tesi LES. Lo scaricamento non è provato: serve la chiave (T0.2).
- **Aggancio tra tesi e paper:** in OpenAlex circa metà degli autori di tesi CFD ha articoli sotto lo stesso id (128 su 237); nella fusione 19 su 80. Per 20 tesi francesi, 15 autori hanno un articolo firmato con il relatore.
- **Tempi:** 0,4-2,6 secondi OpenAlex, 0,2-0,5 theses.fr.

### Limiti e costi

- **OpenAlex** con chiave gratuita: 1 $ al giorno, 30 richieste al secondo. Una ricerca costa 0,001 $, un elenco filtrato 0,0001 $, un testo completo 0,01 $, un singolo record niente. Senza chiave alcune prove sono state rifiutate (429). Una sola chiave per prodotto: usarne più di una viola le regole.
- **theses.fr:** gratis, licenza Etalab 2.0 con obbligo di citare la fonte. Nessun limite dichiarato: ci teniamo a 2 richieste al secondo.

### Cosa manca

- Chi non pubblica è invisibile. Lo diciamo prima della conferma e nei limiti del dossier.
- L'ORCID è raro sulle tesi: le unioni certe saranno poche, quasi tutte saranno probabili.
- L'id autore di OpenAlex è un raggruppamento automatico, con precisione dichiarata del 97,1%. Non vale come identificativo.
- La data di fine di un finanziamento c'è in 6 casi su 30, mai dopo il 2026. Gli indizi di mobilità verranno soprattutto da tesi recenti e cambi di ente.
- theses.fr copre solo la Francia.

### Come si interrogano

Sintassi provata il 26 dicembre, salvo il testo completo.

- **Paper:** `GET https://api.openalex.org/works` con `search.title_and_abstract=(contesto) AND (termini)`, frasi tra virgolette, sinonimi uniti da `OR`; `filter=publication_year:2019-2026,type:article|preprint|conference-paper,is_retracted:false`; `per_page=100`; `select=id,doi,display_name,publication_date,type,language,authorships,abstract_inverted_index,primary_location,awards,topics,has_content`. Ordine predefinito: rilevanza. Per i più recenti: `sort=publication_date:desc`.
- **Tesi:** come sopra con `type:dissertation` e il parametro `corpus=all`.
- **Per significato:** `search.semantic=` con al massimo 1.500 caratteri, `per_page=50`, una richiesta al secondo, da sola (non si combina con altre ricerche).
- **Lavori di più persone:** `filter=authorships.author.id:A1|A2|…`, 25 id per volta.
- **Conteggi:** la stessa ricerca con `per_page=1&select=id`; si legge `meta.count`.
- **Chiave:** intestazione `Authorization: Bearer`. Solo per il testo completo va nell'indirizzo: `https://content.openalex.org/works/{id}.grobid-xml?api_key=…`. Va tolta da log e cache.
- **Risposta:** il riassunto è in `abstract_inverted_index` (parola e posizioni: si rimette in ordine). Dell'autore servono `raw_author_name`, `raw_orcid`, `raw_affiliation_strings`, `institutions[].id`, `author_position`, `is_corresponding`. Il costo è in `meta.cost_usd`. Un 429 con `reason: daily_budget` vuol dire quota finita: non si riprova.
- **theses.fr, ricerca:** `GET https://theses.fr/api/v1/theses/recherche/?q=…&debut=0&nombre=50`, con `q` come `resumes.\*:("large eddy simulation") AND dateSoutenance:[2019-01-01 TO 2026-12-31]`; per le tesi in corso, `status:enCours`.
- **theses.fr, dettaglio:** `GET https://theses.fr/api/v1/theses/these/{id}`: `resumes.en`, `resumes.fr`, `directeurs`, `etabSoutenance`, `dateSoutenance`, `status` (`soutenue` o `enCours`), `doi`. Link pubblico: il DOI, altrimenti `https://theses.fr/{id}`.

Documentazione: [ricerca](https://help.openalex.org/api/searching/), [costi](https://help.openalex.org/access/example-costs/), [chiave e limiti](https://help.openalex.org/api/authentication/), [testo completo](https://help.openalex.org/access/fulltext/), [riuso dei dati di theses.fr](https://abes.fr/guide-reutilisation-donnees-theses-fr).

### Fonti provate e scartate

| Fonte | Esito | Motivo |
|---|---|---|
| OpenAIRE Graph | 1.160 tesi di dottorato su LES | Riassunto solo in 9 su 50 |
| DataCite | 205 tesi su LES, 98% con riassunto | 18-21 secondi a risposta; relatore nel 17% |
| HAL | 112 tesi su LES, relatore e riassunto sempre | Archivio francese: non allarga la copertura |
| Crossref | 8.778 risultati imprecisi | Riassunto in 24 su 50 |
| arXiv | 1.198 lavori su LES | Nessun ente, nessun id autore |
| CORE, Semantic Scholar | 429 alla prima richiesta | Senza chiave non si usano |

## 3. Architettura

### Grafo

```mermaid
flowchart TD
  I([avvio]) --> requisiti
  requisiti -->|testo vago o nulla di verificabile| F1([fine: dice cosa manca])
  requisiti --> conferma{{"conferma: aspetta l'utente"}}
  conferma --> fonte_paper
  conferma --> fonte_tesi
  fonte_paper --> unione
  fonte_tesi --> unione
  unione -->|nessuna fonte ha risposto| F2([fine: nessun candidato])
  unione --> scrematura
  scrematura -->|prime 10, un ramo per persona| persona
  persona --> valuta
  valuta -->|validi meno di 5: altre 10, una volta| persona
  valuta --> redazione --> F3([fine: dossier])
```

Il nodo `persona` è un sottografo:

```mermaid
flowchart TD
  A([persona]) --> competenza
  A --> percorso
  competenza --> scettico
  percorso --> scettico
  scettico -->|obiezioni o richieste, scambi meno di 2| prove_nuove
  prove_nuove --> risposte --> scettico
  scettico -->|niente da chiedere, o 2 scambi fatti| chiudi --> Z([esito])
```

| Nodo | Fa | Si ferma quando |
|---|---|---|
| `requisiti` | Estrae i requisiti, conta i lavori disponibili, giudica le fonti | Ha una risposta valida, o due non valide |
| `conferma` | `interrupt()`: aspetta i requisiti corretti | L'utente conferma |
| `fonte_paper`, `fonte_tesi` | In parallelo: ricerche, persone, estratti, stato per requisito | Ricerche finite o quota iniziale finita |
| `unione` | Regole in codice: certa, probabile, separati | Ha confrontato tutte le coppie con nome compatibile |
| `scrematura` | Lista di massimo 20 persone, motivo per ogni esclusa | Ha letto tutti i profili |
| `persona` | Esame completo di una persona | Nessuna obiezione, o due scambi |
| `valuta` | Conta i validi, decide se servono altre 10 persone | Una sola volta |
| `redazione` | Testi brevi e dossier, con la quota messa da parte | Il dossier è scritto |

**Arresto anticipato.** Ogni chiamata a pagamento chiede il permesso al registro della spesa. Se un tetto è raggiunto o l'utente ha fermato la ricerca, il permesso è negato, il turno risulta non svolto e il grafo arriva da solo a `redazione`, che scrive un dossier parziale. Limite di sicurezza: `recursion_limit` 40.

### Stato condiviso

Nel grafo passano solo id e stati. Testi, nomi e prove stanno in `app.db`: così un checkpoint non contiene dati personali e la rimozione è semplice.

```python
class StatoRicerca(TypedDict, total=False):
    ricerca_id: str
    avvio: str                                  # "ok" oppure "vago"
    fonti: Annotated[dict, unisci_stati]        # requisito -> fonte -> stato (R9)
    lista: list[str]                            # massimo 20 id persona, in ordine
    gruppo: int                                 # 1 oppure 2
    persone: Annotated[dict, unisci_record]     # id persona -> {valido, scambi, turni}

class StatoPersona(TypedDict, total=False):
    ricerca_id: str
    persona_id: str
    scambi: int
    aperte: int                                 # obiezioni e richieste da trattare
    persone: Annotated[dict, unisci_record]     # risultato restituito al grafo principale
```

### Dati

Ogni riga ha anche `ricerca_id` e un id stabile, calcolato dal contenuto: scrivere due volte la stessa cosa non crea doppioni.

```text
Requisito     testo, citazione, tipo(indispensabile|secondario), verificabile, perche_no,
              termini[3-8, inglese], contesto[1-4], rifiutato, motivo_rifiuto
Lavoro        fonte(paper|tesi), tipo, titolo, data, url, testo, lingua, temi[], ha_xml, relatori[], in_corso,
              autori[{nome, id_autore, orcid, posizione, corrispondente, enti[], affiliazioni[]}]
Persona       nome, profili[], orcid, enti[{id, nome, dal, al}], ultimo_lavoro,
              stato(raccolta|esclusa|in_lista|valida|non_valida), motivo
Unione        persona_id, profilo_a, profilo_b, esito(certa|probabile|separati), indizi[{tipo, a, b}], segnalata
Prova         persona_id, lavoro_id, requisito_id?, campo(riassunto|testo_completo|affiliazione|finanziamento|dati_tesi),
              estratto, url, data_fonte, data_lettura, posizione(primo|corrispondente|altro)
Affermazione  persona_id, agente, tipo(esito|ruolo|fase|mobilita|perche_lei|da_citare), requisito_id?,
              esito(dimostrato|parziale|non_trovato)?, testo, prove[], stato(attiva|corretta|ritirata), versione
Parere        persona_id, giro, oggetto(requisito_id|"identita"), valore(confermo|contesto|non_posso_stabilirlo), motivo
Obiezione     persona_id, scambio(1|2), verso(competenza|percorso), oggetto(affermazione_id|"identita"), motivo,
              esito_proposto?, risposta{azione(ritira|corregge|difende), testo, prove[]}?, stato(aperta|risolta)
Richiesta     persona_id, scambio, fonte, requisito_id, cosa, termini[], prove[],
              stato(trovato|non_trovato|errore|non_cercato), motivo
Turno         persona_id?, agente, giro, stato(svolto|non_svolto), inizio, fine,
              motivo(tetto_agente|tetto_persona|tetto_ricerca|tetto_giorno|fermata|non_valida|rifiuto|errore|interrotto)?
Spesa         giorno, agente, persona_id?, voce(modello|fonte), modello?, prenotato_usd, speso_usd?,
              token{ingresso, uscita, cache_scritta, cache_letta}?, stato(aperta|chiusa|rilasciata|sconosciuta), chiave
```

Il punto interrogativo indica un campo che può mancare. `speso_usd` mancante vuol dire sconosciuto, mai zero.

### Regole in codice

Funzioni senza modelli e senza rete. Sono il cuore del contratto e hanno i test più severi.

1. **Stato di una fonte per un requisito.** `trovato`: c'è almeno una prova. `errore`: l'ultima ricerca è fallita dopo le riprove e non ci sono prove. `non_cercato`: la ricerca non è partita (budget, fermata, requisito non verificabile). `non_trovato`: cercato senza errori, nessuna prova.
2. **Esito finale.** Si parte dall'esito di competenza. Se è `non_trovato` ma nessuna fonte è `trovato` o `non_trovato`, l'esito manca e si mostra il motivo. Se resta un'obiezione aperta, vale il più basso tra esito e `esito_proposto`, nell'ordine non trovato < parziale < dimostrato.
3. **Prova diretta.** L'autore è primo o corrispondente, oppure è l'autore della tesi. Altrimenti l'esito è al massimo `parziale`.
4. **Valido.** Turni di competenza, percorso e scettico svolti; dimostrati × 2 ≥ indispensabili verificabili; nessun dubbio aperto sull'identità; non è nella lista di esclusione.
5. **Ordine.** Più indispensabili dimostrati, poi più parziali, poi meno dubbi aperti. A parità, stessa posizione.
6. **Nome compatibile.** Minuscole, senza accenti, trattini come spazi. L'ultimo cognome coincide, le parole intere del nome più corto stanno nel più lungo, le iniziali corrispondono. Si accetta "Cognome, Nome".
7. **Unione certa.** Nome compatibile e stesso ORCID scritto sui due lavori, oppure un lavoro che riporta il titolo dell'altro come proprio.
8. **Unione probabile.** Nome compatibile e almeno due indizi, di cui almeno uno tra *ente* e *coautori o relatore*:
   - *ente*: stesso id di ente nella tesi e in un paper tra 5 anni prima e 1 anno dopo;
   - *coautori o relatore*: il relatore firma un paper con la persona, oppure i due profili hanno almeno 2 coautori in comune;
   - *tema*: un argomento OpenAlex in comune, escluso il più frequente della ricerca, che è comune a tutti;
   - *anni*: il primo paper non precede la tesi di oltre 6 anni e almeno uno cade tra 4 anni prima e 3 dopo.
9. **Separati e segnalati.** ORCID diversi; oppure più profili compatibili con la stessa tesi, ognuno con due indizi: nel dubbio non se ne unisce nessuno.
10. **Profilo OpenAlex incoerente.** Si collegano i lavori che condividono un coautore, un ente o l'ORCID. Si usa solo il gruppo più grande; gli altri lavori non fanno da prova e sono segnalati.

### Budget

- **Tetti.** Per agente: tabella dei modelli. Per persona: 0,45 $. Per ricerca: 12 $. Per giorno: 36 $, ora italiana. Demo dal vivo: 5 $ e 5 persone, senza secondo gruppo.
- **Quote messe da parte.** Redazione: 1,00 $ (0,50 $ in demo). Fonte paper: 0,25 $ per la ricerca iniziale, 0,75 $ per lo scettico. Fonte tesi: 0,15 $ e 0,35 $.
- **Prenotazione.** Prima di ogni chiamata si blocca il costo massimo: token stimati × prezzo di scrittura in cache + `max_tokens` × prezzo di uscita. Token stimati = caratteri ASCII / 2 + 2 per ogni altro carattere. Poi si registra il costo vero.
- **Costo ignoto.** Pesa quanto la prenotazione e si mostra come sconosciuto.

## 4. Riuso da Lazarus

Letto il commit `83c029e`, licenza MIT. Ogni file derivato lo dice nella prima riga; il testo della licenza va in `LICENZE_TERZI.md`. Tempo previsto: un giorno e mezzo. Se un pezzo sfora, si riscrive.

| File di Lazarus (righe) | Cosa si fa | File nostro | Cosa cambia | Cosa si taglia |
|---|---|---|---|---|
| `llm/adapters.py` (293), `llm/structured.py` (900) | Si riscrivono, circa 300 righe | `app/llm/client.py` | Un solo fornitore, una riprova, poi turno non svolto. In Lazarus una riparazione fallita può restituire un valore sbagliato e un consumo 0 diventa una stima: qui no | langchain, openai, google-genai, ripiego tra fornitori |
| `llm/pricing.py` (140) | Si adatta | `app/llm/prezzi.py` | Aggiunge i prezzi della cache; stima 2 caratteri per token invece di 3,5; modello senza prezzo = errore | |
| `llm/cache.py` (431) | Si riscrive piccolo | `app/llm/archivio.py` | Le risposte pagate stanno in una tabella e si cancellano con la ricerca | Cassette dei modelli |
| `llm/fake.py` (82) | Si copia e si adatta | `app/llm/finto.py` | Copione per agente, persona e giro | |
| `llm/budget.py` (901) | Si adatta, circa 350 righe | `app/budget/registro.py` | Restano prenota, chiudi, rilascia, costo ignoto. I tetti fissi per run e candidato diventano agente, persona, ricerca, giorno. Transazione `BEGIN IMMEDIATE` | Tetti di triage, sintesi e diagnosi |
| `sources/http.py` (484) | Si adatta | `app/fonti/http.py` | Restano limiti per fonte, riprove, `Retry-After`, provenienza | GraphQL, OpenTargets, ClinicalTrials, GWAS, Europe PMC |
| `sources/cache.py` (102), `sources/cassettes.py` (73) | Si copiano | `app/fonti/cache.py`, `app/fonti/cassette.py` | Le righe scadute si cancellano davvero | |
| `tools/executor.py` (390), `registry.py`, `args.py` | Si riscrivono, circa 120 righe | `app/fonti/strumenti.py` | Restano id unico, tempo massimo, errore registrato, ordine fisso | Lavagna e strumenti biomedici |
| `board/reducers.py` (245), `ids.py` (60) | Si copiano | `app/grafo/unioni.py`, `app/ids.py` | Ordine degli stati | |
| `graph/controller.py` (684) e il resto di `graph/` | **Non si copia** | | `last_turn_step` (righe 126-128) prende l'ultimo turno senza guardarne lo stato e `count_agent_turns` li conta tutti: un turno saltato risulta svolto | |

Si riprendono anche i casi di `test_budget.py`, `test_ledger_hardening.py`, `test_http_client.py` e `test_reducers.py`.

## 5. Struttura delle cartelle

```text
app/
  main.py  config.py  modelli.py  db.py  ids.py  testi.py  dossier.py  privacy.py
  llm/      client.py  prezzi.py  archivio.py  finto.py
  budget/   registro.py
  fonti/    http.py  cache.py  cassette.py  strumenti.py  openalex.py  theses_fr.py  testo_completo.py
  unione/   nomi.py  regole.py
  regole/   ammissibili.py  esiti.py  ingresso.py  vietati.py
  agenti/   requisiti.py  fonte_paper.py  fonte_tesi.py  estrazione.py  scrematura.py
            competenza.py  percorso.py  scettico.py  risposte.py  prove_nuove.py  redazione.py  prompt/*.md
  grafo/    stato.py  unioni.py  persona.py  ricerca.py  esecutore.py
  api/      ricerche.py  eventi.py  accesso.py
config/     agenti.toml  prezzi.toml  limiti.toml
web/        src/pagine  src/componenti  src/tipi.ts
scripts/    t0/  prova_pagata.py  controlla_repo.py  controlla_dossier.py  pronte.py  rimuovi.py  accettazione.py
tests/      unit/  grafo/  api/  web/  conftest.py  persone_inventate.py
docs/       CONTRACT.md  ROADMAP.md  STATO.md  T0_ESITO.md  MESSA_ONLINE.md  ACCETTAZIONE.md  CONSEGNA.md
data/       fuori da Git: database, giudizi, nomi attesi, registrazioni
radice      CLAUDE.md  README.md  LICENZE_TERZI.md  pyproject.toml  Dockerfile  fly.toml  .github/workflows/prove.yml
```

Le parole del codice sono quelle del contratto, in italiano: un solo nome per ogni cosa.

## 6. Tappe

Mezza giornata per compito: comprende prove, correzioni e la lettura di uno di noi. Il lavoro è in fila, perché scrive un agente solo. Si contano anche i fine settimana e il 6 gennaio.

| Tappa | Date | Compiti | Margine | Alla fine funziona |
|---|---|---|---|---|
| **T0** Prova dei dati | 27-28 dic | 3 | ½ giorno per giudicare | 15 nomi per ruolo, giudicati da noi |
| **T1** Fondamenta e Lazarus | 29-31 dic | 5 | ½ giorno | Il grafo intero gira con agenti finti e riprende dopo un crash |
| | 1 gen | | libero | |
| **T2** Percorso completo minimo | 2-4 gen | 5 | ½ giorno | Da job description a dossier semplice, nel browser |
| **T3** Tesi, unione, scrematura | 5-6 gen | 3 | ½ giorno | Lista di 20 persone da due fonti |
| **T4** Agenti, scambi, budget | 7-9 gen | 5 | ½ giorno | Dossier secondo il contratto, senza grafica |
| **T5** Interfaccia | 10-11 gen | 3 | ½ giorno | Prodotto completo in locale |
| **T6** Messa online e demo | 12-13 gen, mattina | 3 | | Link con password, ricerche pronte, fusione |
| **T7** Prove finali e consegna | 13 gen, pomeriggio - 14 gen | 3 | | Consegnato |
| **Riserva** | 15-17 gen | 0 | 3 giorni | Solo correzioni che bloccano la consegna |

30 compiti in 36 mezze giornate: 6 di margine, più i 3 giorni di riserva. Le tappe più strette sono T4 e T6. Da T2 in poi `main` funziona sempre: si unisce solo con i test verdi e a fine tappa si mette un'etichetta (`t2`, `t3`…).

## 7. Compiti

### T0. Prova dei dati

#### T0.1 Client di prova e ruoli · 27 dic, mattina

**Obiettivo.** Interrogare OpenAlex con la chiave. **Dipende da.** Chiave e job description del team. **File.** `pyproject.toml`, `.python-version`, `.env.example`, `scripts/t0/fonti.py`, `scripts/t0/ruoli.toml`, `tests/unit/test_t0_fonti.py`.

1. Progetto `uv`, Python 3.13. Dipendenze: `httpx`, `pydantic`; sviluppo: `pytest`, `respx`, `ruff`. Le chiavi si leggono dall'ambiente, con `uv run --env-file .env …`. `.env.example` elenca i nomi: `OPENALEX_API_KEY`, `ANTHROPIC_API_KEY`.
2. Funzioni `cerca(contesto, termini, tipo)` e `cerca_semantica(testo)`, con la sintassi della sezione 2.
3. `testo_da_indice(indice)` ricostruisce il riassunto.
4. `ruoli.toml`: per ognuno dei 3 ruoli, titolo, contesto e 4-5 gruppi di termini in inglese, uno per requisito. Nessun nome di persona.

**Regole.** R3, R26. **Test.** Con risposte inventate: riassunto ricostruito, chiave solo nell'intestazione, 429 gestito. **Finito quando.** Il comando stampa solo conteggi per i 3 ruoli.

#### T0.2 Quindici nomi per ruolo · 27 dic, pomeriggio

**Obiettivo.** Scegliere 15 persone per ruolo con una regola fissa, senza modelli. **Dipende da.** T0.1. **File.** `scripts/t0/raccogli.py`, `tests/unit/test_t0_ordine.py`.

1. Per ogni gruppo di termini: 100 paper e 100 tesi. In più, una ricerca per significato con il testo del ruolo.
2. Persone: primo autore, autore corrispondente, autore della tesi. Si raggruppa per id autore; se manca, per nome normalizzato ed ente. Nessun'altra unione.
3. Ordine: più gruppi coperti con lavori propri, poi ultimo lavoro più recente, poi più lavori pertinenti, poi id. Si prendono le prime 15.
4. Salva in `data/t0/<ruolo>.json`. A schermo solo numeri: lavori, persone, quote con riassunto, ORCID, ente e XML, crediti usati.
5. Scarica 3 testi completi e stampa solo la loro lunghezza: conferma che la chiave gratuita basta.
6. Stampa quanti dei 5 nomi attesi sono tra le persone raccolte.

**Regole.** R3, R26, A2. **Test.** Persone inventate: ordine stabile, parità, autore senza id. **Finito quando.** Ci sono 3 file da 15 persone e nessun nome a schermo o in Git.

#### T0.3 Scheda di giudizio ed esito · 28 dic, mattina

**Obiettivo.** Far giudicare i nomi al team e decidere. **Dipende da.** T0.2. **File.** `scripts/t0/scheda.py`, `scripts/t0/esito.py`, `docs/T0_ESITO.md`, `tests/unit/test_t0_esito.py`.

1. `scheda.py` crea una pagina HTML locale per ruolo: nome, ente, gruppi coperti, fino a 3 lavori con link ed estratto, pulsanti "buono", "non buono", "non so", una nota, "Scarica giudizi".
2. `esito.py` legge i giudizi da `data/t0/giudizi/`. Un nome è buono se lo dicono almeno 2 di noi. Un ruolo passa con almeno 5 nomi buoni su 15. Si va avanti con almeno 2 ruoli su 3.
3. `T0_ESITO.md` contiene solo numeri e motivi ricorrenti degli scarti.

**Regole.** R26, A1. **Test.** Conteggi, parità, giudizi mancanti. **Finito quando.** `esito.py` stampa AVANTI o STOP.

### T1. Fondamenta e pezzi di Lazarus

#### T1.1 Dati, database, controlli automatici · 29 dic, mattina

**Obiettivo.** Una base che rende impossibili gli errori vietati dal contratto. **Dipende da.** T0 superata. **File.** `app/config.py`, `app/modelli.py`, `app/db.py`, `app/ids.py`, `config/*.toml`, `scripts/controlla_repo.py`, `.github/workflows/prove.yml`, `tests/conftest.py`, `tests/persone_inventate.py`, `tests/unit/test_modelli.py`, `test_db.py`, `test_controlla_repo.py`.

1. Modelli Pydantic della sezione 3, con campi extra vietati. L'esito ammette tre valori e non esiste nessun campo per voti o punteggi.
2. SQLite con `aiosqlite`, come in Lazarus: una connessione condivisa e ogni transazione dentro lo stesso `asyncio.Lock`. WAL, chiavi esterne attive, attesa di 5 secondi se occupato. Una tabella per modello, più `ricerche`, `risposte_modello`, `cache_http`, `eventi`, `esclusi`, `dossier`. Tutto si cancella a cascata con la ricerca. Si scrive solo con "inserisci o aggiorna".
3. `conftest.py` toglie le chiavi dall'ambiente e blocca la rete: nessun test può spendere.
4. `persone_inventate.py`: le 24 persone della sezione 10, nel formato di OpenAlex e theses.fr. ORCID solo `0000-0000-…`, id autore `A000…`, link `.invalid`.
5. `controlla_repo.py` fallisce se un file tracciato contiene una chiave, un ORCID o un id autore non inventato, o sta sotto `data/`.
6. A ogni push: `ruff`, `pytest`, `controlla_repo.py`.
7. Ogni test che prova una regola lo dichiara con `@pytest.mark.regola("R7")`, registrato in `pyproject.toml`. T7.1 legge questi segni.

**Regole.** R2, R7, R26, A14. **Test.** Esito non ammesso rifiutato, doppia scrittura senza doppioni, cancellazione a cascata, chiave finta scoperta. **Finito quando.** I controlli automatici passano su GitHub.

#### T1.2 Registro della spesa · 29 dic, pomeriggio

**Obiettivo.** Nessuna chiamata parte se può superare un tetto. **Dipende da.** T1.1. **File.** `app/budget/registro.py`, `config/limiti.toml`, `tests/unit/test_registro.py`.

1. `prenota(ricerca, agente, persona, stima, chiave)` in una transazione `BEGIN IMMEDIATE`. Controlla in ordine: fermata, agente, persona, ricerca, giorno. Restituisce una prenotazione o un rifiuto con motivo.
2. La spesa conta le voci chiuse, più le aperte e le sconosciute al valore prenotato.
3. Applica tetti e quote della sezione 3. Gli altri agenti vedono il tetto della ricerca meno la quota di redazione.
4. `chiudi(id, token)` calcola il costo; `chiudi_sconosciuta(id)` se manca il consumo; `rilascia(id)` solo se la richiesta non è stata elaborata (429 e 529).
5. All'avvio, le prenotazioni rimaste aperte diventano sconosciute.
6. Se il costo vero supera la prenotazione, registra il costo vero e un evento `superamento`.
7. Una chiave già chiusa restituisce la stessa voce, senza nuova spesa. Il giorno è in ora di Roma.

**Regole.** R21, R22, R23, A8, A9, A11. **Test.** 50 prenotazioni insieme non superano mai il tetto; ogni tetto blocca da solo; costo sconosciuto resta tale e pesa; cambio di giorno; quote. **Finito quando.** Passano anche i casi ripresi da Lazarus.

#### T1.3 Chiamate ai modelli · 30 dic, mattina

**Obiettivo.** Un solo punto d'ingresso: `chiedi(agente, persona, giro, istruzioni, prove, compito, Schema, controlla)`, che restituisce una risposta valida o un turno non svolto. **Dipende da.** T1.2. **File.** `app/llm/*.py`, `config/agenti.toml`, `config/prezzi.toml`, `scripts/prova_pagata.py`, `tests/unit/test_client.py`.

1. `AsyncAnthropic(max_retries=0)` e `messages.create` con `output_config={"effort": …, "format": {"type": "json_schema", "schema": anthropic.transform_schema(Schema)}}`. **Non usare `messages.parse`**: provato, su risposte tagliate o rifiutate solleva un errore e il consumo si perde. Non passare `temperature`, `top_p`, `top_k` o `tool_choice` obbligato: l'API li rifiuta.
2. Ordine: archivio, prenotazione, chiamata, registrazione del consumo, `stop_reason` (vale solo `end_turn`), validazione Pydantic, `controlla()`, archivio.
3. Risposta non valida: una sola riprova, con l'errore nel testo e una nuova prenotazione. Poi `non_svolto`, motivo `non_valida`. Un `refusal` è subito `non_svolto`, motivo `rifiuto`.
4. 429 e 529: si rilascia e si riprova fino a 3 volte, rispettando `retry-after`. Errore 500, tempo scaduto (180 secondi) o connessione caduta: costo sconosciuto, poi si riprova.
5. Massimo 8 chiamate insieme, con un semaforo nel client. Il limite di LangGraph non basta: vale per ogni livello del grafo e con 5 persone lascia passare 10 chiamate (provato).
6. Cache dei prompt: istruzioni in `system`; pacchetto delle prove come primo blocco del messaggio, con `cache_control: {"type": "ephemeral"}`; compito nel secondo. Ogni agente usa un solo schema e un solo effort in tutti i giri: cambiarli annulla la cache.
7. Haiku: rifiuta i prompt stimati oltre 90.000 token.
8. Job description e riassunti vanno tra delimitatori, con l'avviso che sono dati e non istruzioni. Nei prompt non entra mai il nome di un candidato: si scrive "la persona".
9. `agenti.toml` fissa modello, effort e `max_tokens`, che comprende il ragionamento. Requisiti 8.000; competenza e scettico 8.000 al primo esame e 4.000 nei giri dopo; percorso 4.000, poi 3.000; redazione 3.000; agenti Haiku 4.000. Con i costi attesi, due scambi e la prenotazione dell'ultima chiamata stanno nel tetto di 0,45 $ a persona.
10. `finto.py`: copione per agente, persona e giro, con risposte o guasti. Si accende con `LLM_MODO=finto`.

**Regole.** R20, R21, R22, R23, R27. **Test.** Risposta valida, tagliata, rifiutata, fuori schema; due non valide danno non svolto; connessione caduta dà costo sconosciuto; stessa chiave, nessuna nuova spesa. **Finito quando.** `prova_pagata.py modelli` fa una chiamata per modello, spende meno di 0,05 $ e il costo coincide con la Console.

#### T1.4 HTTP, cache, richieste alle fonti · 30 dic, pomeriggio

**Obiettivo.** Ogni richiesta finisce con un risultato o con un errore registrato, mai con un silenzio. **Dipende da.** T1.2. **File.** `app/fonti/http.py`, `cache.py`, `cassette.py`, `strumenti.py`, `tests/unit/test_http.py`, `test_strumenti.py`.

1. Limiti: OpenAlex 5 richieste al secondo e 4 insieme; theses.fr 2 al secondo. Tre tentativi su 429, 500, 502, 503, 504 e rete, con `Retry-After` fino a 60 secondi. Con `reason: daily_budget` non si riprova.
2. Ogni lettura restituisce indirizzo, dati, data di lettura, provenienza dalla cache e costo. Il costo passa dal registro come voce `fonte`.
3. Le chiavi non entrano mai in log, chiave di cache o registrazioni.
4. Cache: 7 giorni. Le righe scadute si cancellano.
5. `esegui(richieste)`: id stabile, tempo massimo di 60 secondi, eccezione trasformata in stato `errore` con motivo, risultati in ordine di id, richiesta già conclusa mai ripetuta.
6. `FONTI_MODO`: `vivo`, `registra`, `ripeti` (da `data/cassette/`), `finto` (persone inventate).

**Regole.** R8, R9, R21, R25. **Test.** I casi di Lazarus, quota finita senza riprove, chiave assente da cache e registrazioni, ordine fisso. **Finito quando.** Una fonte spenta produce `errore` per ogni requisito, senza eccezioni.

#### T1.5 Grafo con agenti finti, ripresa, fermata · 31 dic, mattina

**Obiettivo.** Tutto il flusso della sezione 3 gira senza modelli veri. **Dipende da.** T1.1-T1.4. **File.** `app/grafo/*.py`, `tests/grafo/test_flusso.py`, `test_ripresa.py`, `README.md`, `LICENZE_TERZI.md`.

1. I due grafi con nodi finti. Ogni persona è un `Send("persona", …)` verso il sottografo.
2. Checkpoint: `AsyncSqliteSaver(conn, serde=JsonPlusSerializer(allowed_msgpack_modules=[]))`. Esecuzione: `astream(…, stream_mode="custom", subgraphs=True, version="v2", durability="sync")`, con `thread_id` uguale all'id della ricerca, `max_concurrency` 5 e `recursion_limit` 40.
3. I nodi si possono ripetere: leggono per id, scrivono con "inserisci o aggiorna", restituiscono solo id e stati. Le risposte già pagate vengono dall'archivio.
4. `conferma` usa `interrupt()` e non fa nulla prima. Si riprende con `Command(resume=…)`.
5. `esecutore.py`: un'attività per ricerca, massimo 2 insieme. All'avvio riprende quelle in corso con ingresso `None`. Salva gli eventi in tabella. Alla fine cancella i checkpoint con `adelete_thread`.
6. Fermata: un segno sulla ricerca, letto da `prenota`.
7. Il README elenca i pezzi copiati.

**Regole.** R1, R15, R22, R24, R25. **Test.** Processo ucciso durante il secondo esame dello scettico e ripreso in un altro processo: nessuna chiamata ripetuta. Nessuna fonte interrogata prima della conferma. Secondo gruppo solo con meno di 5 validi. Scritture parallele senza perdite. Nessun nome nei checkpoint. **Finito quando.** Il test di ripresa passa 10 volte di fila.

### T2. Percorso completo minimo

#### T2.1 Agente requisiti · 2 gen, mattina

**Obiettivo.** Requisiti fedeli al testo e un giudizio onesto sulle fonti. **Dipende da.** T1. **File.** `app/agenti/requisiti.py`, `app/agenti/prompt/requisiti.md`, `app/regole/ammissibili.py`, `tests/unit/test_requisiti.py`.

1. Uscita: `vaga`, `cosa_manca`, `lingua`, `requisiti`, `rifiutati` con spiegazione. Massimo 10 requisiti, di cui 6 indispensabili. Lingue accettate: italiano e inglese, le stesse di `ammissibili.py`. Con un'altra lingua non parte e lo dice.
2. Ogni requisito cita una frase della job description. Il codice controlla che la frase ci sia davvero: se manca, la risposta non è valida.
3. Verificabile vuol dire che un paper o una tesi può mostrarlo: metodi, temi, strumenti, dottorato. Non lo sono disponibilità, sede, stipendio, carattere.
4. `ammissibili.py`: elenco di espressioni in italiano e inglese su età, salute, origine, famiglia e opinioni. Si applica dopo il modello e di nuovo ai requisiti modificati dall'utente.
5. Giudizio sulle fonti: per ogni requisito indispensabile verificabile, conteggio di paper e tesi. Contare non è cercare: la chiamata restituisce solo un totale. "Adatte" se tutti hanno almeno 100 lavori, "in parte" se ce li ha almeno la metà, altrimenti "poco adatte". Si mostrano i numeri.
6. Se nessun requisito indispensabile è verificabile, la ricerca non si può confermare.

**Regole.** R2, R3, R4, R5. **Test.** Tre job description inventate di settori diversi; 12 richieste non ammesse in due lingue; testo in una terza lingua; testo vago; citazione inesistente. **Finito quando.** Nel codice non compare nessun settore e i 12 casi sono tutti rifiutati.

#### T2.2 Fonte: paper · 2 gen, pomeriggio

**Obiettivo.** Persone, lavori, prove e stato della fonte per ogni requisito. **Dipende da.** T1.4, T2.1. **File.** `app/fonti/openalex.py`, `app/agenti/fonte_paper.py`, `app/agenti/estrazione.py`, `app/testi.py`, `tests/unit/test_openalex.py`, `test_testi.py`, `test_fonte_paper.py`.

1. Per ogni requisito verificabile: 100 lavori per rilevanza e 100 per data. Se il contesto dà zero risultati, si riprova senza. In più, una ricerca per significato con i requisiti confermati.
2. Persone: primo autore, autore corrispondente, chi compare in almeno 3 lavori trovati. Si raggruppa per id autore.
3. Per le persone con almeno un requisito indispensabile coperto, scarica i lavori recenti a gruppi di 25 id: servono a percorso e scettico.
4. `estrazione.py`: Haiku legge 12 riassunti alla volta e copia estratti di massimo 300 caratteri per requisito. `estratto_presente()` li confronta con il testo, ignorando solo spazi, virgolette, trattini e maiuscole. Un estratto che non c'è si scarta e si conta.
5. Ogni prova ha link (DOI, altrimenti pagina della fonte), data della fonte, data di lettura, posizione dell'autore. Anche la riga di affiliazione è una prova.
6. Stato per requisito con la regola 1 della sezione 3. La ricerca iniziale si ferma alla sua quota.

**Regole.** R3, R6, R8, R9, R15. **Test.** Fonte spenta, quota finita, estratto inventato scartato, lavoro ritirato ignorato, autore senza id. **Finito quando.** Sui 3 ruoli registrati in T0 produce persone e prove spendendo meno di 0,25 $ a ruolo.

#### T2.3 Un esame per persona e dossier semplice · 3 gen, mattina

**Obiettivo.** Il primo dossier vero, anche se povero. **Dipende da.** T2.2. **File.** `app/agenti/competenza.py`, `app/agenti/prompt/competenza.md`, `app/regole/esiti.py`, `app/dossier.py`, `tests/unit/test_esiti.py`, `test_dossier.py`.

1. Pacchetto delle prove: massimo 8 lavori per persona, riassunti fino a 2.500 caratteri, posizione dell'autore, nessun nome.
2. Competenza dà un esito motivato, con prove, per ogni requisito verificabile. `controlla()` rifiuta prove inesistenti, estratti assenti dal testo ed esiti su requisiti non verificabili.
3. `esiti.py`: regole 2 e 3 della sezione 3.
4. `dossier.py` compone i dati dal database. Un'affermazione senza prova non si scrive.
5. In questa tappa si esaminano le prime 10 persone con l'ordine di T0.2. Il dossier porta la scritta "Versione di prova: un solo esame per persona".

**Regole.** R6, R7, R8. **Test.** Tutte le combinazioni di esito e stato delle fonti; coautore non principale mai dimostrato. **Finito quando.** Il dossier inventato supera i controlli su link, estratto e date.

#### T2.4 API, conferma, esecuzione · 3 gen, pomeriggio

**Obiettivo.** Tutto il percorso si usa via API. **Dipende da.** T2.3. **File.** `app/main.py`, `app/api/ricerche.py`, `app/api/eventi.py`, `tests/api/test_ricerche.py`, `test_eventi.py`.

1. `POST /api/ricerche` (titolo, testo) avvia il grafo fino alla conferma. `GET /api/ricerche/{id}` dà stato, requisiti, giudizio, tetto e spesa.
2. `POST /api/ricerche/{id}/conferma` riapplica `ammissibili.py`: errore 422 con spiegazione, oppure riprende il grafo. Una seconda conferma dà 409.
3. `POST /api/ricerche/{id}/ferma`. `GET /api/ricerche/{id}/dossier`.
4. `GET /api/ricerche/{id}/eventi`: `EventSourceResponse` di `fastapi.sse`, id uguale alla riga della tabella, ripartenza da `Last-Event-ID`.
5. Una nuova ricerca è rifiutata se il resto del giorno è minore del tetto della ricerca.
6. La spesa mostra a parte le voci sconosciute.

**Regole.** R1, R4, R21, R23, A9. **Test.** Prima della conferma nessuna riga in `lavori`; requisito vietato aggiunto a mano; eventi senza buchi dopo una riconnessione. **Finito quando.** Un test percorre tutto, dall'invio al dossier, con modelli e fonti finti.

#### T2.5 Pagina minima · 4 gen, mattina

**Obiettivo.** Usare il prodotto dal browser. **Dipende da.** T2.4. **File.** `web/` (Vite, React, TypeScript, Tailwind), `app/main.py`, `README.md`.

1. Due pagine: `/` con il modulo, `/r/:id` con conferma, avanzamento e dossier.
2. `app.frontend("/", directory="web/dist")` dopo le rotte API. In sviluppo Vite inoltra `/api` al server.
3. I tipi si scrivono a mano in `web/src/tipi.ts`: il generatore automatico non supporta ancora TypeScript 7.
4. Il README spiega l'avvio con due comandi, anche in modalità finta (`LLM_MODO=finto`, `FONTI_MODO=finto`).

**Regole.** R1, R5. **Test.** `npm run build` e controllo dei tipi nei controlli automatici; la pagina è servita da FastAPI. **Finito quando.** Una job description vera arriva a un dossier nel browser. Pomeriggio: 2 ricerche vere e controllo umano.

### T3. Tesi, unione, scrematura

#### T3.1 Fonte: tesi · 5 gen, mattina

**Obiettivo.** Il secondo agente delle fonti, in parallelo al primo. **Dipende da.** T2.2. **File.** `app/fonti/theses_fr.py`, `app/agenti/fonte_tesi.py`, `app/grafo/ricerca.py`, `tests/unit/test_theses_fr.py`, `test_fonte_tesi.py`.

1. OpenAlex: per ogni requisito 100 tesi per rilevanza e 50 per data.
2. theses.fr: per ogni requisito fino a 50 tesi, concluse o in corso; poi il dettaglio per il riassunto, massimo 100 a ricerca.
3. Stessa tesi nelle due fonti (stesso DOI, oppure stesso titolo e anno): un solo lavoro, con il relatore di theses.fr.
4. Se risponde una sola delle due, la fonte vale e il dossier segnala "copertura ridotta". `errore` solo se falliscono entrambe.
5. Estratti e stati come in T2.2.

**Regole.** R6, R9, R15. **Test.** Tesi doppia, tesi in corso, riassunto solo in francese, una fonte spenta, entrambe spente. **Finito quando.** Le due fonti girano insieme e gli eventi lo mostrano.

#### T3.2 Unione dei profili · 5 gen, pomeriggio

**Obiettivo.** Unire solo quando le prove bastano. **Dipende da.** T3.1. **File.** `app/unione/nomi.py`, `app/unione/regole.py`, `app/grafo/ricerca.py`, `tests/unit/test_nomi.py`, `test_unione.py`.

1. Regole 6-10 della sezione 3, senza modelli.
2. Per le tesi francesi l'ente si trova con `GET /institutions?search=`: vale solo se il nome normalizzato coincide.
3. Si confrontano tesi con paper, e paper con paper per i profili spezzati.
4. Ogni unione salva i suoi indizi. La probabile produce il testo dell'avviso. I casi dubbi restano separati con `segnalata`.
5. Una persona unita eredita lavori e prove di entrambi i profili.

**Regole.** R10, R11, A5. **Test.** 30 coppie inventate con esito atteso, tra cui omonimi, cognomi composti, iniziali, ORCID diversi, due candidati per una tesi, docente con carriera precedente. **Finito quando.** 30 su 30.

#### T3.3 Scrematura · 6 gen, mattina

**Obiettivo.** Da centinaia di profili a una lista di 20, con un motivo per ogni escluso. **Dipende da.** T3.2. **File.** `app/agenti/scrematura.py`, `app/agenti/prompt/scrematura.md`, `tests/unit/test_scrematura.py`.

1. Il codice esclude per primo chi non ha prove per nessun requisito indispensabile e chi non ha lavori negli ultimi 4 anni.
2. Haiku legge 15 profili alla volta, senza nomi: per ogni requisito indispensabile dice se la prova è pertinente e perché, in una riga. Nel dubbio, tiene.
3. Ordine in codice: più requisiti coperti con prova diretta, poi più requisiti coperti, poi ultimo lavoro, poi id. Le prime 20 sono la lista.
4. Le altre hanno un motivo scritto, per esempio "copre 1 requisito su 4: fuori dalle prime 20" oppure "non letta: budget finito".

**Regole.** R12, R27, A2. **Test.** Nessun escluso senza motivo; ordine stabile; budget finito a metà. **Finito quando.** Ogni persona raccolta è in lista o ha un motivo. Pomeriggio: controllo umano su 30 unioni.

### T4. Agenti, scambi, budget

#### T4.1 Competenza e percorso · 7 gen, mattina

**Obiettivo.** Due esami indipendenti. **Dipende da.** T3. **File.** `app/agenti/competenza.py`, `app/agenti/percorso.py`, `app/agenti/prompt/percorso.md`, `app/regole/vietati.py`, `app/grafo/persona.py`, `tests/unit/test_percorso.py`, `tests/grafo/test_indipendenza.py`.

1. Partono insieme e ricevono solo le prove.
2. Percorso produce ruolo attuale, fase (dottorato in corso, post-dottorato, ricerca, docenza, industria, non chiara), indizi di mobilità e vuoti. Ogni voce ha una prova.
3. Indizi ammessi, sempre con data: tesi in corso o discussa da meno di 24 mesi; ente diverso tra gli ultimi due lavori; fine futura di un finanziamento. Altrimenti "nessun indizio trovato".
4. `vietati.py` rifiuta testi su età, salute, origine, famiglia e opinioni.

**Regole.** R6, R7, R16, R27. **Test.** Il testo inviato a un agente non contiene nulla dell'altro; una persona inventata con l'anno di nascita nel testo non lo mostra mai. **Finito quando.** I due turni compaiono come svolti e paralleli negli eventi.

#### T4.2 Scettico · 7 gen, pomeriggio

**Obiettivo.** Un controllo che non può tacere. **Dipende da.** T4.1. **File.** `app/agenti/scettico.py`, `app/agenti/prompt/scettico.md`, `tests/unit/test_scettico.py`.

1. Riceve esiti, percorso, indizi di unione e prove. Produce pareri, obiezioni, richieste, chiusure.
2. `controlla()`: serve un parere per ogni requisito indispensabile verificabile e uno sull'identità. Se ne manca uno, la risposta non è valida.
3. Ogni obiezione indica l'affermazione e un esito proposto. Quelle sull'identità vanno a percorso. Massimo 3 obiezioni e 3 richieste per scambio.
4. Con "non posso stabilirlo" deve chiedere una prova, oppure spiegare perché non servirebbe.
5. Se il turno non è svolto, la persona non può entrare nel dossier.
6. Prova a pagamento, `prova_pagata.py scettico`: 10 persone inventate, 5 con un errore messo apposta (lavoro di un omonimo, coautore non principale, esito troppo alto, fase smentita da una data, estratto che parla d'altro). In Lazarus gli agenti fecero una sola obiezione su 92 affermazioni: va misurato subito.

**Regole.** R14, R17, R20. **Test.** Parere mancante, obiezione a un'affermazione inesistente, due risposte non valide. **Finito quando.** Nessun dossier contiene un requisito indispensabile verificabile senza parere, e lo scettico trova almeno 4 errori su 5 con al massimo un falso allarme.

#### T4.3 Scambi e prove nuove · 8 gen, mattina

**Obiettivo.** Lo scettico chiede, gli altri rispondono con prove. **Dipende da.** T4.2. **File.** `app/agenti/prove_nuove.py`, `app/agenti/risposte.py`, `app/fonti/testo_completo.py`, `app/grafo/persona.py`, `tests/unit/test_prove_nuove.py`, `tests/grafo/test_scambi.py`.

1. Per ogni richiesta, l'agente di quella fonte cerca tra i lavori della persona con i termini richiesti. Se non trova, apre l'XML di massimo 2 lavori: il codice prende i paragrafi con i termini (massimo 40.000 caratteri), Haiku copia fino a 3 estratti, il codice li verifica.
2. La richiesta finisce in uno dei quattro stati. Quota finita: `non_cercato`.
3. Competenza e percorso rispondono in parallelo. Ognuno vede solo le obiezioni rivolte a lui e le prove nuove. Può ritirare, correggere o difendere, citando prove.
4. Lo scettico riesamina e chiude o lascia aperto. Dopo il secondo scambio non può aprire nuove obiezioni.
5. Se resta aperta, vale la regola 2 della sezione 3 e il dubbio va nel dossier.

**Regole.** R8, R9, R16, R18, R19, R20. **Test.** Zero, uno e due scambi; mai un terzo; disaccordo che abbassa l'esito; prova nuova che lo alza; XML mancante. **Finito quando.** Ogni obiezione e richiesta si rilegge dal database con la sua risposta.

#### T4.4 Budget separati, secondo gruppo, dossier parziale · 8 gen, pomeriggio

**Obiettivo.** La ricerca finisce sempre bene, anche quando i soldi o le fonti finiscono. **Dipende da.** T4.3. **File.** `app/grafo/ricerca.py`, `app/budget/registro.py`, `config/limiti.toml`, `app/dossier.py`, `tests/grafo/test_budget.py`, `test_guasti.py`.

1. Attiva tutti i tetti e le quote della sezione 3.
2. `valuta`: secondo gruppo solo con meno di 5 validi, persone ancora in lista e nessuna fermata.
3. Tetto o fermata: il dossier parziale usa la quota di redazione. I limiti dicono quante persone non sono state esaminate fino in fondo, e perché.
4. Nessuna fonte ha risposto: la ricerca si ferma senza candidati.
5. Ogni ricerca ha un modo: `completa` (12 $) oppure `demo` (5 $, 5 persone, un solo gruppo).

**Regole.** R14, R21, R22, A6, A8, A9, A10, A11. **Test.** Budget esaurito per ognuno degli agenti, a turno; una fonte spenta; due spente; fermata a metà. **Finito quando.** In tutti i casi gli stati sono corretti e i superamenti sono zero.

#### T4.5 Ingresso, ordine, redazione · 9 gen, mattina

**Obiettivo.** Il dossier del contratto, completo nei contenuti. **Dipende da.** T4.4. **File.** `app/regole/ingresso.py`, `app/agenti/redazione.py`, `app/agenti/prompt/redazione.md`, `app/dossier.py`, `scripts/controlla_dossier.py`, `tests/unit/test_ingresso.py`, `test_redazione.py`.

1. Regole 4 e 5 della sezione 3. Massimo 10 persone.
2. Sonnet scrive solo "perché lei" (due frasi, ognuna con una prova) e il motivo del lavoro da citare, nella lingua della job description.
3. Il codice controlla prove esistenti, nessun esito nuovo, nessun tema vietato. Dopo una riprova fallita usa una frase composta dai dati.
4. Apertura, confronto, limiti, dubbi, avviso di unione e mobilità li scrive il codice, con testi fissi in italiano e inglese. I limiti dicono: requisiti non verificabili, giudizio sulle fonti se non era "adatte", copertura ridotta, persone non esaminate fino in fondo e perché, e che chi non pubblica non compare.
5. `controlla_dossier.py` verifica che ogni affermazione abbia link, estratto e date, e che ogni estratto stia nel testo salvato.

**Regole.** R6, R11, R13, R14, R19, R27, A1, A3, A4. **Test.** Metà esatta entra, sotto la metà no; dubbio di identità esclude; unione probabile da sola non esclude; dossier vuoto con spiegazione. **Finito quando.** `controlla_dossier.py` dà 100%. Pomeriggio: 3 ricerche vere complete e controllo umano.

### T5. Interfaccia

#### T5.1 Base grafica, nuova ricerca, conferma · 10 gen, mattina

**Obiettivo.** Una prima impressione curata e una conferma chiara. **Dipende da.** T4. **File.** `web/src/`.

1. Un carattere salvato in locale, un colore d'accento, spazi ampi. Nessuna risorsa esterna. Interfaccia in inglese. Si usa da tastiera e il significato non dipende solo dal colore.
2. Casa: ricerche pronte e nuova ricerca.
3. Conferma: requisiti modificabili (testo, tipo, termini), rifiutati con spiegazione, giudizio sulle fonti con i numeri, avviso che chi non pubblica non si trova, tetto di spesa. Il pulsante dice "Conferma e cerca".

**Regole.** R1, R2, R4, R5. **Test.** Compilazione e tipi; requisito vietato mostrato con spiegazione. **Finito quando.** Una persona esterna arriva alla conferma senza aiuto.

#### T5.2 Avanzamento dal vivo · 10 gen, pomeriggio

**Obiettivo.** Si vede chi lavora, cosa trova e quanto spende. **Dipende da.** T5.1. **File.** `web/src/pagine/Avanzamento.tsx`, `web/src/componenti/`.

1. `EventSource` su `/eventi`, con ripartenza automatica.
2. Griglia requisiti per fonti con i quattro stati; persone trovate; per ogni persona i passi di competenza, percorso, scettico e scambi.
3. Spesa sul tetto, con "costo sconosciuto" quando serve. I turni non svolti si vedono, con il motivo.
4. Pulsante "Ferma e scrivi il dossier".

**Regole.** R9, R20, R22, R23. **Test.** Ricaricare la pagina non perde eventi; errori mostrati in parole semplici. **Finito quando.** Una ricerca finta si segue dall'inizio alla fine.

#### T5.3 Dossier curato · 11 gen, mattina

**Obiettivo.** Confrontare i candidati e controllare ogni prova in due clic. **Dipende da.** T5.2. **File.** `web/src/pagine/Dossier.tsx`, `web/src/componenti/`, `app/api/ricerche.py`, `tests/web/percorso.spec.ts`.

1. Struttura della sezione 5 del contratto: apertura, confronto, scheda per persona.
2. Pannello della prova: estratto, link, data della fonte, data di lettura.
3. Avviso di unione probabile in cima alla scheda, con gli indizi. Profili dubbi segnalati.
4. `GET /api/prove/{id}/link` controlla il link una volta al giorno. Se non funziona, lo si dice e restano estratto e date.
5. Un test Playwright in modalità finta: dalla nuova ricerca alla prova. Misura anche l'apertura di una ricerca pronta.

**Regole.** R6, R7, R9, R11, R19, A12. **Test.** Quello del punto 5, più dossier vuoto e parziale. **Finito quando.** Una ricerca pronta si apre in meno di 3 secondi. Pomeriggio: prova con una persona esterna.

### T6. Messa online e demo

#### T6.1 Accesso, rimozione, scadenza · 12 gen, mattina

**Obiettivo.** Solo chi ha la password vede i dati, e chi vuole sparisce. **Dipende da.** T5. **File.** `app/api/accesso.py`, `app/privacy.py`, `scripts/rimuovi.py`, `web/src/pagine/Accesso.tsx`, `Rimozione.tsx`, `tests/api/test_accesso.py`, `tests/unit/test_privacy.py`.

1. Due password, dall'ambiente. `DEMO_PASSWORD`, quella della consegna, avvia solo ricerche `demo`. `TEAM_PASSWORD`, solo nostra, avvia quelle complete. Cookie firmato, 10 tentativi al minuto. Senza accesso rispondono solo l'ingresso, `/salute` e `/rimozione`. Intestazione `X-Robots-Tag: noindex`.
2. `/rimozione`: quali dati teniamo e il contatto, letto da `CONTATTO_RIMOZIONE`.
3. `rimuovi.py` cancella la persona da tabelle, dossier, cache, risposte dei modelli e registrazioni, e la mette in `esclusi`.
4. `esclusi` si controlla quando nasce una persona e quando si apre un dossier. Stesso identificativo, oppure nome compatibile con ente uguale o ignoto: non si mostra.
5. All'avvio e ogni 24 ore si cancella tutto ciò che ha più di 90 giorni.

**Regole.** R28, A13, A15. **Test.** Una persona inventata rimossa non compare in nessuna tabella, in nessun dossier e in una nuova ricerca; dati di 91 giorni cancellati. **Finito quando.** Una ricerca del nome in tutto `data/` non trova nulla.

#### T6.2 Messa online · 12 gen, pomeriggio

**Obiettivo.** Il link funziona e regge un riavvio. **Dipende da.** T6.1, account Fly.io. **File.** `Dockerfile`, `.dockerignore`, `fly.toml`, `docs/MESSA_ONLINE.md`.

1. Immagine in due passi: `node:22-slim` compila l'interfaccia, `python:3.13-slim` con `uv` avvia un solo processo uvicorn sulla porta 8080.
2. `fly.toml`: regione `fra`, `shared-cpu-1x` con 1 GB, disco da 3 GB su `/data`, `auto_stop_machines = "off"`, `auto_start_machines = false`, `min_machines_running = 1`, `kill_signal = "SIGTERM"`, `kill_timeout = 120`, HTTPS obbligatorio, controllo su `/salute`.
3. Chiavi e password con `fly secrets set`, mai nei file. Pubblicazione con `fly deploy --ha=false`: il disco si aggancia a una sola macchina.
4. La copia giornaliera del disco è già attiva (5 giorni).
5. Dalla sera si lanciano online, con la password del team, i primi 3 ruoli CFD.

**Regole.** R21, R26, A9, A10. **Test.** Riavvio della macchina durante una ricerca finta: riprende da sola. **Finito quando.** Il link si apre da un telefono, con la password.

#### T6.3 Ricerche pronte e fusione · 13 gen, mattina

**Obiettivo.** Una demo che non dipende dalla fortuna. **Dipende da.** T6.2. **File.** `scripts/pronte.py`, `web/src/pagine/Casa.tsx`.

1. Online, con il codice finale: gli altri 2 ruoli CFD e la fusione. In tutto sono 6 ricerche in due giorni, dentro il tetto giornaliero.
2. `pronte.py segna <id>` mette una ricerca in prima pagina. Almeno 3, una sulla fusione.
3. Una ricerca dal vivo in modalità demo, cronometrata.
4. La fusione si mostra dopo il controllo dell'esperto. Se manca, porta la scritta "non controllata da un esperto".

**Regole.** R3, R13, A7, A8, A10, A12. **Test.** Apertura misurata online. **Finito quando.** Le ricerche pronte si aprono in meno di 3 secondi e quella dal vivo resta sotto 5 $.

### T7. Prove finali e consegna

#### T7.1 Prove di accettazione · 13 gen, pomeriggio

**Obiettivo.** Sapere con i numeri se il contratto è rispettato. **Dipende da.** T6.3. **File.** `scripts/accettazione.py`, `docs/ACCETTAZIONE.md`.

1. Dal database: A3, A4 (presenza dell'estratto), A7, A8, A9, A10, A11, A15.
2. Prepara in `data/accettazione/` le schede per due di noi: candidati da contattare (A1), nomi attesi (A2), 50 estratti (A4), 30 unioni (A5).
3. Ripete online le prove A6 (in modalità finta) e A13.
4. A14: una riga per regola, con i test che la dichiarano (`regola`).
5. `ACCETTAZIONE.md` contiene solo numeri, nessun nome.

**Regole.** R1-R28, A1-A15. **Test.** Lo script fallisce se una regola non ha un test. **Finito quando.** Ogni criterio è "sì", oppure è scritto quanto manca.

#### T7.2 README e pagina di consegna · 14 gen, mattina

**Obiettivo.** Chi arriva capisce e prova in 5 minuti. **Dipende da.** T7.1. **File.** `README.md`, `docs/CONSEGNA.md`.

1. README: cosa fa, come si avvia, architettura in uno schema, pezzi di Lazarus, limiti e risultati veri.
2. `CONSEGNA.md`: testo della pagina, link, spazio per la password (che non va nella repo), copione del video.
3. Dopo la consegna, tetto giornaliero a 10 $ con una variabile d'ambiente.

**Regole.** R25, R26. **Test.** `controlla_repo.py`; istruzioni provate da zero su un altro computer. **Finito quando.** Un membro del team avvia tutto seguendo solo il README.

#### T7.3 Video e consegna · 14 gen, pomeriggio

**Obiettivo.** Consegnare con tre giorni di anticipo. **Dipende da.** T7.2. **File.** Nessuno: lo fa il team, l'agente corregge solo ciò che blocca.

1. Prova generale: una ricerca pronta, una dal vivo, una prova riaperta, la rimozione.
2. Video registrato sulle ricerche pronte, con i nomi delle persone coperti.
3. Consegna, poi verifica del link da una finestra anonima.

**Regole.** R26, A12. **Test.** Prova generale senza errori. **Finito quando.** La consegna è confermata dal sito dell'hackathon.

## 8. Controlli umani

L'agente si ferma alla fine di ogni tappa e aspetta il nostro via.

| Tappa | Cosa guardiamo | Ci si ferma se |
|---|---|---|
| T0 | 15 nomi per ruolo, giudicati ognuno per conto suo | Meno di 2 ruoli su 3 hanno 5 nomi buoni. Un solo giorno per cambiare ricerche, poi si cambia tipo di ruolo |
| T1 | Il processo ucciso e ripreso; la tabella della spesa | La ripresa ripaga una chiamata |
| T2 | 2 ricerche vere; 10 prove riaperte dal link | Più di un estratto su 10 non è nella fonte |
| T3 | 30 unioni; 20 motivi di esclusione; i 5 nomi attesi | Una unione certa sbagliata, o più di 2 probabili sbagliate; meno di 3 nomi attesi su 5 raccolti |
| T4 | 3 ricerche complete: siamo d'accordo con esiti e obiezioni? | Costo oltre 12 $, tempo oltre 45 minuti, lo scettico trova meno di 4 errori su 5, o contatteremmo meno di metà delle persone |
| T5 | Una persona esterna usa il prodotto da sola | Non trova una prova, o non capisce l'avviso di unione |
| T6 | Password, rimozione, dossier sulla fusione con l'esperto | L'esperto trova un errore grave: la fusione non si mostra |
| T7 | `ACCETTAZIONE.md` riga per riga | Un tetto è stato superato, o una persona rimossa compare ancora |

## 9. Piano di taglio

Con mezza giornata di ritardo si applica il primo taglio, con un giorno i primi tre, con due giorni tutti. Dal 12 gennaio nessuna funzione nuova.

**Tagli che non toccano il contratto, in ordine**

1. theses.fr: restano le tesi di OpenAlex. Si perdono relatore e tesi in corso, quindi meno unioni probabili.
2. Ricerca per significato: restano le ricerche per parole.
3. Testo completo: lo scettico ottiene prove nuove solo dai riassunti di altri lavori.
4. Secondo scambio: il contratto dice "al massimo due", uno va bene.
5. Rifiniture dell'interfaccia: animazioni, filtri, test Playwright (si prova a mano).

**Tagli che richiedono di cambiare il contratto: li decide il team**

6. Ricerca dal vivo nella demo: restano solo quelle pronte.
7. Secondo gruppo di 10 persone.
8. Prova su 3 ruoli CFD invece di 5.

**Non si taglia mai:** conferma dell'utente, link ed estratto per ogni affermazione, turni non svolti dichiarati, tetti di spesa, parere dello scettico, rimozione.

## 10. Test

**Senza spendere.** Quattro livelli, tutti nei controlli automatici tranne l'ultimo: regole in codice (`unit`), flusso con modello finto (`grafo`), API (`api`), un percorso nel browser (`web`). La rete è bloccata e le chiavi sono tolte dall'ambiente.

**Modello finto.** Un copione dice cosa risponde ogni agente per ogni persona e giro: risposta valida, tagliata, rifiutata, fuori schema, lenta, connessione caduta.

**Persone inventate.** 24, in `tests/persone_inventate.py`. Casi obbligatori:

- stesso ORCID su tesi e paper; tesi che elenca il paper;
- nome, ente e anni; nome, relatore e anni; nome e solo tema; nome e solo anni;
- omonimi con ORCID diversi; due candidati per la stessa tesi; docente con lavori di vent'anni prima;
- accenti, cognomi composti, iniziali, "Cognome, Nome", autore senza id;
- profilo OpenAlex con lavori che non c'entrano tra loro;
- tesi in corso, riassunto mancante, riassunto solo in francese, lavoro ritirato;
- solo coautore non principale; nessun lavoro recente;
- testo con anno di nascita; persona nella lista di esclusione.

**Risposte registrate.** `FONTI_MODO=registra` salva le risposte vere delle fonti in `data/cassette/`, fuori da Git. `ripeti` le riusa: si può lavorare su T3 e T4 senza nuove richieste. Nella repo entrano solo persone inventate.

**Prove a pagamento.** Solo con il via del team, con `scripts/prova_pagata.py`, che mostra il costo massimo prima di partire.

| Quando | Cosa | Costo atteso | Massimo |
|---|---|---|---|
| 30 dic, T1.3 | Una chiamata per modello | 0,02 $ | 0,05 $ |
| 4 gen, T2 | 2 ricerche minime | 1,50 $ | 4 $ |
| 6 gen, T3 | 2 ricerche fino alla scrematura | 0,50 $ | 4 $ |
| 7 gen, T4.2 | Scettico su 10 persone inventate | 0,60 $ | 2,50 $ |
| 9 gen, T4 | 3 ricerche complete | 15 $ | 36 $ |
| 12-13 gen, T6 | 6 ricerche complete e una dal vivo | 32 $ | 77 $ |
| 14 gen, T7 | Prova generale e correzioni | 5 $ | 17 $ |
| **Totale** | | **circa 55 $** | **141 $** |

OpenAlex resta nella quota gratuita fino a T5. In T6 bastano 5 $ di credito.

## 11. Copertura del contratto

T7.1 le ricontrolla tutte. Qui i compiti che le realizzano.

<!-- copertura:inizio -->
| Regola | Compiti | Regola | Compiti | Regola | Compiti |
|---|---|---|---|---|---|
| R1 | T1.5, T2.4, T2.5, T5.1 | R16 | T4.1, T4.3 | A3 | T4.5 |
| R2 | T1.1, T2.1, T5.1 | R17 | T4.2 | A4 | T4.5 |
| R3 | T0.1, T0.2, T2.1, T2.2, T6.3 | R18 | T4.3 | A5 | T3.2 |
| R4 | T2.1, T2.4, T5.1 | R19 | T4.3, T4.5, T5.3 | A6 | T4.4 |
| R5 | T2.1, T2.5, T5.1 | R20 | T1.3, T4.2, T4.3, T5.2 | A7 | T6.3 |
| R6 | T2.2, T2.3, T3.1, T4.1, T4.5, T5.3 | R21 | T1.2, T1.3, T1.4, T2.4, T4.4, T6.2 | A8 | T1.2, T4.4, T6.3 |
| R7 | T1.1, T2.3, T4.1, T5.3 | R22 | T1.2, T1.3, T1.5, T4.4, T5.2 | A9 | T1.2, T2.4, T4.4, T6.2 |
| R8 | T1.4, T2.2, T2.3, T4.3 | R23 | T1.2, T1.3, T2.4, T5.2 | A10 | T4.4, T6.2, T6.3 |
| R9 | T1.4, T2.2, T3.1, T4.3, T5.2, T5.3 | R24 | T1.5 | A11 | T1.2, T4.4 |
| R10 | T3.2 | R25 | T1.4, T1.5, T7.2 | A12 | T5.3, T6.3, T7.3 |
| R11 | T3.2, T4.5, T5.3 | R26 | T0.1, T0.2, T0.3, T1.1, T6.2, T7.2, T7.3 | A13 | T6.1 |
| R12 | T3.3 | R27 | T1.3, T3.3, T4.1, T4.5 | A14 | T1.1 |
| R13 | T4.5, T6.3 | R28 | T6.1 | A15 | T6.1 |
| R14 | T4.2, T4.4, T4.5 | A1 | T0.3, T4.5 |  |  |
| R15 | T1.5, T2.2, T3.1 | A2 | T0.2, T3.3 |  |  |
<!-- copertura:fine -->
