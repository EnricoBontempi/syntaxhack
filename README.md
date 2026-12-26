# syntaxhack

Talent Dossier (nome provvisorio) aiuta startup deep-tech e recruiter specializzati a trovare persone rare che non si trovano su LinkedIn.

L'utente incolla una posizione e la sua job description, poi conferma i requisiti. Un team di agenti cerca in fonti pubbliche, all'inizio paper e tesi, e consegna un dossier con al massimo 10 candidati. Ogni affermazione ha un link, un estratto e una data, così chiunque può ricontrollarla.

## Stato

La repo contiene contratto, roadmap e regole di lavoro. Il codice non c'è ancora: si parte da T0, la prova dei dati.

- **[docs/CONTRACT.md](docs/CONTRACT.md)**: cosa fa il prodotto. È l'unica fonte di verità: se qualcosa non coincide, vale il contratto. Va letto per primo.
- [docs/ROADMAP.md](docs/ROADMAP.md): scelte tecniche, fonti, architettura, compiti e date.
- [CLAUDE.md](CLAUDE.md): come lavora chi scrive il codice.

## Cosa viene da Lazarus

Il progetto riuserà cinque pezzi generici di [Lazarus](https://github.com/EnricoBontempi/lazarus), pubblicato con licenza MIT:

1. chiamate ai modelli linguistici;
2. controllo del budget;
3. richieste HTTP e cache;
4. esecuzione degli strumenti;
5. unione delle scritture fatte in parallelo.

Per ora non è stato copiato nulla. Chi copia un pezzo aggiorna questo elenco e conserva la nota di licenza. Tutto il resto è nuovo.

## Regole per chi contribuisce

- Nessun nome reale di candidato nella repo: né nel codice, né nei test, né negli esempi, né nei messaggi di commit.
- Chiavi, dati, cache e dossier restano fuori da Git.
- Solo informazioni professionali pubbliche. Il resto è nella sezione Privacy del contratto.
