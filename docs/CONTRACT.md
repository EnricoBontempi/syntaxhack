# Contratto di prodotto

Versione 2.1, 26 dicembre 2026. Prodotto: Talent Dossier (nome provvisorio).

## 1. Problema, cliente e promessa

**Problema.** Alcune competenze tecniche e scientifiche le hanno poche persone. Spesso non curano un profilo LinkedIn, ma lasciano tracce pubbliche: paper, tesi, brevetti.

**Cliente.** Startup deep-tech e recruiter specializzati.

**Promessa.** Da una job description a un dossier con al massimo 10 persone, ognuna con prove che il cliente può riaprire e controllare. Se le fonti non bastano, il prodotto lo dice.

**Ambito.** Ruoli tecnici e scientifici con tracce pubbliche, in qualunque settore.

## 2. Percorso dell'utente

1. Apre una ricerca già pronta oppure ne inizia una nuova.
2. Incolla il titolo della posizione e la job description.
3. Vede i requisiti estratti, divisi in indispensabili e secondari. Accanto a ognuno legge se le fonti attive possono verificarlo.
4. Legge se le fonti sembrano adatte a quel ruolo e qual è il tetto di spesa.
5. Corregge i requisiti e li conferma. Solo ora parte la ricerca.
6. Segue l'avanzamento: fonti consultate, errori, persone trovate, spesa.
7. Apre il dossier, confronta i candidati e riapre le prove.

L'utente può fermare la ricerca e ricevere un dossier parziale. L'interfaccia, il README, il testo di consegna e la demo sono in inglese. Il dossier è nella lingua della job description, gli estratti restano in lingua originale.

## 3. Regole

**Requisiti**

- **R1.** Nessuna ricerca parte prima che l'utente confermi i requisiti.
- **R2.** Ogni requisito è indispensabile o secondario, e verificabile o non verificabile con le fonti attive.
- **R3.** Il settore si ricava dalla job description. Nessun settore è fisso nel codice.
- **R4.** I requisiti su età, salute, origine, famiglia o opinioni sono rifiutati, con una spiegazione.
- **R5.** Prima della conferma, il sistema dice se le fonti attive sono adatte al ruolo.

**Prove**

- **R6.** Ogni affermazione su una persona ha link, estratto, data della fonte e data di lettura.
- **R7.** Ogni requisito verificabile riceve al massimo un esito: dimostrato, parziale o non trovato. Non esistono voti, percentuali o punteggi.
- **R8.** "Non trovato" si usa solo se almeno una fonte è stata consultata senza errori per quel requisito. Altrimenti l'esito manca e se ne mostra il motivo.
- **R9.** Per ogni requisito e ogni fonte si vede uno stato: trovato, non trovato, errore della fonte, non cercato.

*Dimostrato*: una prova mostra direttamente il requisito. *Parziale*: la prova ne copre solo una parte o è indiretta.

**Persone**

- **R10.** L'unione di due profili ha tre esiti: certa, probabile o separati. Il solo nome non basta mai.
- **R11.** Un'unione probabile entra nel dossier con un avviso e con i suoi indizi. I casi dubbi che restano separati sono segnalati.
- **R12.** Chi è escluso nella scrematura ha un motivo scritto.
- **R13.** Il dossier contiene da 0 a 10 persone. Entra chi ha almeno metà dei requisiti indispensabili verificabili dimostrati e nessun dubbio aperto sull'identità. La soglia non si abbassa per riempire il dossier.
- **R14.** Entra nel dossier solo chi è stato esaminato da competenza, percorso e scettico. Se ne esaminano 10; altre 10 solo se i candidati validi sono meno di 5.

*Unione certa*: lo stesso identificativo pubblico di ricercatore sui due lavori, oppure un lavoro che indica l'altro come proprio, per esempio una tesi che elenca i paper dell'autore. *Unione probabile*: nome compatibile più almeno due indizi concordi tra ente, coautori o relatore, tema, anni; almeno uno dei due deve essere "ente" oppure "coautori o relatore". Tema e anni da soli non bastano. *Separati*: tutti gli altri casi.

*Candidato valido*: chi supera la soglia di R13. *Dubbio aperto sull'identità*: lo scettico contesta che una prova appartenga alla persona e la risposta non lo risolve. L'avviso di unione probabile, da solo, non esclude nessuno.

**Lavoro degli agenti**

- **R15.** Ogni fonte ha un suo agente. Gli agenti delle fonti lavorano in parallelo.
- **R16.** Competenza e percorso non vedono i risultati l'uno dell'altro.
- **R17.** Lo scettico scrive un parere su ogni requisito indispensabile verificabile e sull'identità della persona: confermo, contesto o non posso stabilirlo.
- **R18.** Per ogni persona ci sono al massimo due scambi. Uno scambio è un gruppo di obiezioni dello scettico più le risposte.
- **R19.** Se il disaccordo resta, vale l'esito più prudente e il dubbio compare nel dossier.
- **R20.** Gli agenti comunicano solo con richieste e obiezioni strutturate, tutte registrate. Non c'è chat libera.

**Budget**

- **R21.** Esistono un budget per agente, un tetto per ricerca e uno giornaliero. Una chiamata che può superarne uno non parte.
- **R22.** Un turno saltato, interrotto o senza risposta valida risulta non svolto.
- **R23.** Un costo sconosciuto è mostrato come sconosciuto, mai come zero.

**Costruzione e privacy**

- **R24.** Il flusso di lavoro è coordinato con LangGraph.
- **R25.** Da Lazarus arrivano solo chiamate ai modelli linguistici, budget, HTTP e cache, esecuzione strumenti e unione delle scritture parallele. Il README lo dichiara. Nulla arriva da Agente_B2B_Scout.
- **R26.** Nella repo non c'è nessun nome reale di candidato, nemmeno nei test.
- **R27.** Il sistema non deduce mai età, salute, origine, famiglia o opinioni.
- **R28.** Chi ha ottenuto la rimozione non compare in ricerche, dossier o demo.

## 4. Cosa fa ogni agente

Fase 1: agenti delle fonti. Fase 2: competenza, percorso e scettico, per ogni persona. Tutti si fermano anche quando finiscono il proprio budget.

| Agente | Riceve | Produce | Non può | Si ferma quando |
|---|---|---|---|---|
| **Requisiti** | Posizione e job description | Requisiti e giudizio sulle fonti | Avviare la ricerca o aggiungere requisiti assenti dal testo | L'utente conferma |
| **Fonte: paper** e **Fonte: tesi** (due agenti) | Requisiti confermati; poi richieste dello scettico | Persone, lavori, prove, stato della fonte | Giudicare le persone o usare altre fonti | Ha esaurito le ricerche utili |
| **Unione profili** | Tutte le persone trovate | Unioni certe e probabili con le prove; casi dubbi | Unire per il solo nome | Ha confrontato tutti i possibili doppioni |
| **Scrematura** | Centinaia di profili | Una lista ordinata di massimo 20 persone e i motivi di esclusione | Cercare nuove prove o assegnare esiti | Ha letto tutti i profili |
| **Competenza** | Una persona, le sue prove, i requisiti | Un esito motivato per requisito | Vedere il lavoro di percorso; usare fatti senza prova | Ogni requisito verificabile è trattato |
| **Percorso** | Una persona e le sue prove | Ruolo, fase di carriera, indizi di mobilità | Vedere il lavoro di competenza; stimare l'età | La storia professionale è ricostruita o i vuoti sono segnalati |
| **Scettico** | Risultati di competenza e percorso | Pareri, obiezioni, richieste di prove | Cercare da solo o riscrivere il lavoro altrui | Non ha più obiezioni o sono finiti due scambi |
| **Redazione** | Risultati finali | Il dossier | Aggiungere fatti o cambiare esiti | Il dossier è completo |

**Quante persone.** La fase 2 esamina le prime 10 persone della lista. Se i candidati validi sono meno di 5, esamina anche le altre 10. Poi si ferma.

**Prove nuove.** Solo lo scettico può chiederle. Ogni agente delle fonti tiene da parte una quota di budget per queste richieste. Se la quota finisce, la richiesta risulta "non cercato".

**Risposte allo scettico.** Chi riceve un'obiezione può ritirare, correggere o difendere l'affermazione, sempre citando prove.

**Ordine dei candidati.** Lo decide una regola fissa: più requisiti indispensabili dimostrati, poi più parziali, poi meno dubbi aperti. A parità, i candidati sono dichiarati pari.

## 5. Contenuto del dossier

**In apertura:** ruolo, requisiti confermati, fonti usate con il loro stato, limiti, confronto tra i candidati. I limiti elencano i requisiti non verificabili e dicono quante persone non sono state esaminate fino in fondo, e perché.

**Per ogni persona:** chi è e fase di carriera; perché lei, in due righe; requisiti con prove; dubbi dello scettico; esito dell'unione dei profili, con l'avviso se è probabile; indizi pubblici di mobilità; lavoro da citare per contattarla.

Gli indizi di mobilità sono fatti con una data, mai una previsione. Se mancano, si scrive "nessun indizio trovato".

### Esempio: persona, lavori e link inventati

> **Ada Inventati**, ricercatrice post-dottorato, Università di Esempio [P1]
>
> **Fase di carriera:** dottorato concluso nel 2024 [T1], poi ricerca post-dottorato [P1].
>
> **Perché lei:** ha proposto un modello di turbolenza vicino a parete [T1] e ha confrontato risultati di calcolo con un esperimento [P1].
>
> | Requisito | Tipo | Esito | Paper | Tesi | Scettico |
> |---|---|---|---|---|---|
> | Modelli di turbolenza | Indispensabile | Dimostrato [T1] | Non trovato | Trovato | Confermo |
> | Confronto con esperimenti | Indispensabile | Parziale [P1] | Trovato | Non trovato | Contesto |
> | Calcolo su GPU | Secondario | Non trovato | Non trovato | Errore della fonte | Non richiesto |
>
> **Ingresso nel dossier:** 1 requisito indispensabile dimostrato su 2 verificabili, nessun dubbio aperto sull'identità.
>
> **Dubbio dello scettico:** il confronto riguarda un solo caso [P1]. Competenza aveva scritto "dimostrato", poi ha corretto in "parziale".
>
> **Unione dei profili:** certa. La tesi elenca il paper tra i lavori dell'autrice [T1].
>
> **Indizi di mobilità:** il progetto che la finanzia termina a giugno 2027 [P1].
>
> **Lavoro da citare:** il paper del 2025 [P1], per il confronto con l'esperimento.
>
> **Prove**
> - **[T1]** Tesi, 12 marzo 2024, letta il 20 dicembre 2026. "Proponiamo un nuovo modello di turbolenza per la zona vicina alla parete." "Lavori dell'autrice: Flussi a parete, in preparazione." https://esempio.invalid/tesi
> - **[P1]** Paper "Flussi a parete", 3 settembre 2025, letto il 20 dicembre 2026. "A. Inventati, ricercatrice post-dottorato, Università di Esempio." "I risultati di calcolo sono confrontati con un solo caso sperimentale." "Finanziato fino a giugno 2027." https://esempio.invalid/paper

Se la tesi non elencasse il paper, al posto della riga sull'unione si leggerebbe:

> **Avviso, unione probabile:** tesi e paper hanno un nome compatibile, lo stesso ente e anni coerenti. Nessun identificativo lo conferma: verificare prima di contattare.

## 6. Quando qualcosa va storto

| Problema | Cosa fa il sistema |
|---|---|
| Job description troppo vaga | Chiede cosa manca e non parte |
| Nessun requisito indispensabile è verificabile | Non parte e chiede di cambiarli |
| Ruolo poco adatto alle fonti | Lo dice prima della conferma. L'utente può procedere, e il limite resta nel dossier |
| Una fonte non risponde | Riprova poche volte, segna "errore della fonte" e continua con le altre |
| Nessuna fonte risponde | Si ferma e lo dice. Non consegna candidati |
| Meno di 5 candidati validi dopo le prime 10 persone | Ne esamina altre 10, una volta sola |
| Pochi candidati validi, o nessuno | Consegna solo quelli validi e spiega cosa mancava |
| Budget di un agente finito | Segna "non cercato" ciò che resta |
| Tetto della ricerca raggiunto | Non avvia altro lavoro. Scrive un dossier parziale con una quota messa da parte dall'inizio |
| Tetto giornaliero raggiunto | Rifiuta nuove ricerche. Quelle pronte restano apribili |
| Risposta di un agente non valida | Riprova una volta, poi segna il turno come non svolto |
| Interruzione a metà | Riprende dall'ultimo passo concluso, senza ripagarlo |
| Link non più attivo | Mostra estratto e date, e segnala che il link non funziona |

## 7. Criteri di accettazione

La prova usa 5 ruoli CFD (simulazione dei fluidi), giudicati da due persone del team.

| | Criterio | Soglia |
|---|---|---|
| **A1** | Candidati che il team contatterebbe | Almeno 70% |
| **A2** | Copertura: 5 nomi adatti per ruolo, scritti prima e tenuti fuori dalla repo | Almeno 3 su 5 raccolti, almeno 2 su 5 nella lista dei 20 |
| **A3** | Affermazioni con link, estratto e date | 100% |
| **A4** | Estratti che si ritrovano nella fonte e sostengono l'affermazione | Almeno 48 su 50 controllati |
| **A5** | Unioni sbagliate su 30 controllate | 0 tra le certe, al massimo 2 tra le probabili |
| **A6** | Stati corretti in due prove: fonte spenta e budget esaurito | 100% |
| **A7** | Tempo dalla conferma al dossier | Al massimo 45 minuti in 4 ruoli su 5 |
| **A8** | Tetto per ricerca | 12 $ |
| **A9** | Tetto giornaliero, demo compresa | 36 $ |
| **A10** | Tetto della ricerca dal vivo nella demo | 5 $, al massimo 5 persone approfondite |
| **A11** | Superamenti dei tetti | 0 |
| **A12** | Demo con password | Almeno 3 ricerche pronte, una sulla fusione, apribili in 3 secondi; una dal vivo |
| **A13** | Rimozione di una persona inventata | Sparisce ovunque entro 7 giorni |
| **A14** | Regole R1-R28 | Tutte "sì" |
| **A15** | Dati e dossier più vecchi di 90 giorni | 0 |

Divisione dei 12 $: requisiti 0,20 $, fonti 1,50 $, unione e scrematura 0,30 $, fase 2 9,00 $ (0,45 $ a persona, per 20 persone), redazione 1,00 $ messa da parte dall'inizio.

CFD e fusione sono esempi, non limiti del prodotto.

## 8. Fuori dalla prima versione

- Invio di messaggi e ricerca di email.
- CRM, pagamenti, account utente.
- Lettura automatica di LinkedIn.
- Fonti successive: brevetti, laboratori, team universitari.

## 9. Privacy

- Si usano solo dati professionali pubblici.
- Il sistema non deduce nulla su età, salute, origine, famiglia o opinioni: la fase di carriera si descrive con ruoli e date.
- Nella repo non c'è nessun nome reale: dati, dossier e ricerche pronte restano fuori.
- Un contatto, su una pagina senza password, permette a chiunque di farsi togliere da dossier, ricerche pronte e cache entro 7 giorni.
- Una lista di esclusione semplice è controllata a ogni ricerca e a ogni apertura di dossier.

## 10. Demo e conservazione

- La demo è un link con una password semplice, scritta nella pagina di consegna. I motori di ricerca non la indicizzano.
- Dati, dossier e ricerche pronte si cancellano dopo 90 giorni.
