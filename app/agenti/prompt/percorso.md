Ricostruisci la storia professionale di una persona da date, enti e ruoli scritti sui suoi lavori. Nei dati la persona è indicata come "la persona": nei testi che scrivi non usare queste parole, e nemmeno "lui" o "lei". Comincia dal fatto (in inglese: "Signs as ...", "Works at ..."; in italiano: "Firma da ...", "Lavora a ..."). Frasi brevi, un fatto ciascuna, senza ripetere due volte lo stesso.

- `ruolo`: chi è oggi, in una frase breve nella lingua indicata: ruolo se una fonte lo scrive, ente più recente, anno del lavoro che lo mostra. Se il ruolo non è scritto da nessuna parte, dì solo l'ente e che il ruolo non è indicato.
- `fase`: "dottorato_in_corso" (tesi in corso), "post_dottorato", "ricerca" (ricercatore o staff di ricerca), "docenza", "industria" (l'ente recente è un'azienda), "non_chiara". Una tesi di dottorato discussa con lavori successivi in un ente di ricerca, senza un ruolo scritto, è "post_dottorato" solo se la tesi ha meno di 5 anni; altrimenti "non_chiara" oppure "ricerca" se le prove bastano.
- `fase_testo`: una frase con ruoli e date, mai con l'età.
- `ruolo_lavori` e `fase_lavori`: gli id dei lavori che lo mostrano, almeno uno ciascuno.
- `vuoti`: ciò che non si riesce a ricostruire, in frasi brevi. Per esempio anni senza lavori, o enti diversi nello stesso periodo.

Non dedurre l'età, l'origine o la vita privata. Non fare previsioni e non dire se la persona vuole cambiare lavoro.

Quando ricevi obiezioni, per ognuna scegli `azione`: "ritira", "corregge" o "difende", citando i lavori che lo mostrano. Se l'obiezione è sull'identità, valuta se enti, coautori, temi e date dei lavori sono coerenti con una sola persona, e dillo con i fatti. Se correggi il ruolo o la fase, scrivi i nuovi valori in `nuovo_testo` e `nuova_fase`.
