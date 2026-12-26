"""Testi fissi scritti dal codice, nella lingua della job description."""

from typing import Any

FRASI: dict[str, dict[str, str]] = {
    # Scrematura
    "nessun_indispensabile": {
        "it": "Nessun lavoro con firma principale tocca un requisito indispensabile.",
        "en": "No work with a leading authorship touches an essential requirement.",
    },
    "non_recente": {
        "it": "Nessun lavoro negli ultimi {anni} anni: l'ultimo è del {ultimo}.",
        "en": "No work in the last {anni} years: the latest is from {ultimo}.",
    },
    "fuori_dai_letti": {
        "it": "I suoi lavori toccano {n} requisiti indispensabili su {m}: "
        "fuori dai {quanti} profili letti.",
        "en": "Their works touch {n} of {m} essential requirements: "
        "not among the {quanti} profiles read.",
    },
    "fuori_dalla_lista": {
        "it": "Prove dirette per {n} requisiti indispensabili su {m}: fuori dalle prime {quanti}. "
        "{perche}",
        "en": "Direct evidence for {n} of {m} essential requirements: not in the first {quanti}. "
        "{perche}",
    },
    "altro_campo": {
        "it": "I suoi lavori sono in un altro campo. {perche}",
        "en": "Their work is in a different field. {perche}",
    },
    "non_letta": {
        "it": "Profilo non letto: {perche}.",
        "en": "Profile not read: {perche}.",
    },
    # Motivi dei turni
    "tetto_agente": {"it": "budget dell'agente finito", "en": "agent budget used up"},
    "tetto_persona": {"it": "budget per persona finito", "en": "per-person budget used up"},
    "tetto_ricerca": {"it": "tetto della ricerca raggiunto", "en": "search cap reached"},
    "tetto_giorno": {"it": "tetto giornaliero raggiunto", "en": "daily cap reached"},
    "fermata": {"it": "ricerca fermata dall'utente", "en": "search stopped by the user"},
    "non_valida": {"it": "risposta del modello non valida", "en": "invalid model answer"},
    "rifiuto": {"it": "il modello ha rifiutato", "en": "the model declined"},
    "errore": {"it": "errore tecnico", "en": "technical error"},
    "interrotto": {"it": "interrotto", "en": "interrupted"},
    # Unione
    "avviso_unione": {
        "it": "Avviso, unione probabile: i lavori hanno un nome compatibile e {indizi}. "
        "Tra questi profili nessun identificativo comune lo conferma: verificare prima di "
        "contattare.",
        "en": "Warning, probable match: the works share a compatible name and {indizi}. "
        "No shared identifier links these profiles: check before making contact.",
    },
    "unione_certa_orcid": {
        "it": "Certa: lo stesso ORCID è scritto sui lavori collegati.",
        "en": "Certain: the same ORCID is printed on the linked works.",
    },
    "unione_certa_lavoro": {
        "it": "Certa: la tesi riporta il lavoro \"{titolo}\" come proprio.",
        "en": "Certain: the thesis lists \"{titolo}\" as the author's own work.",
    },
    "unione_nessuna": {
        "it": "Un solo profilo d'autore nell'archivio: nessuna unione necessaria.",
        "en": "A single author profile in the index: no merge was needed.",
    },
    "indizio_lavoro_citato": {
        "it": "un lavoro citato nella tesi (\"{b}\")",
        "en": "a work cited in the thesis (\"{b}\")",
    },
    "indizio_ente": {"it": "lo stesso ente ({a})", "en": "the same institution ({a})"},
    "indizio_coautori_o_relatore": {
        "it": "relatore o coautori in comune ({a})",
        "en": "a shared supervisor or co-authors ({a})",
    },
    "indizio_tema": {"it": "lo stesso tema di ricerca", "en": "the same research topic"},
    "indizio_anni": {
        "it": "anni coerenti (tesi {a}, paper {b})",
        "en": "consistent years (thesis {a}, papers {b})",
    },
    "tesi_possibile": {
        "it": "Una tesi con un nome compatibile non è stata unita perché gli indizi non bastano: "
        "\"{titolo}\" ({anno}{ente}), {url}.",
        "en": "A thesis with a compatible name was not merged because the clues are not enough: "
        "\"{titolo}\" ({anno}{ente}), {url}.",
    },
    "una_sola_fonte": {
        "it": "Tutti gli esiti dimostrati vengono da un solo lavoro.",
        "en": "All demonstrated outcomes rest on a single work.",
    },
    "profili_dubbi": {
        "it": "Altri profili con un nome compatibile, non uniti: {n}. "
        "Gli indizi non bastano. {note}",
        "en": "Other profiles with a compatible name, not merged: {n}. "
        "The clues are not enough. {note}",
    },
    "orcid_diversi": {"it": "ORCID diversi.", "en": "Different ORCIDs."},
    "solo_tema_e_anni": {
        "it": "Coincidono solo tema e anni.", "en": "Only topic and years match."
    },
    "omonimia_possibile": {
        "it": "Possibile omonimia.", "en": "Possibly another person with the same name."
    },
    "piu_candidati": {
        "it": "Più profili ugualmente compatibili.", "en": "Several equally compatible profiles."
    },
    "gruppo_discorde": {"it": "Indizi discordi.", "en": "Conflicting clues."},
    "profilo_misto": {
        "it": "Attenzione: nell'archivio questo profilo mescola probabilmente più persone con lo "
        "stesso nome. Controllare le prove prima di contattare.",
        "en": "Caution: this author profile in the index probably mixes several people with the "
        "same name. Check the evidence before making contact.",
    },
    "lavori_dubbi": {
        "it": "Lavori attribuiti dallo stesso archivio ma scollegati dagli altri: {n}. "
        "Non sono stati usati come prova.",
        "en": "Works attributed by the same index but not connected to the others: {n}. "
        "They were not used as evidence.",
    },
    # Mobilità
    "tesi_in_corso": {
        "it": "Dottorato in corso, iniziato nel {data}.",
        "en": "PhD in progress, started in {data}.",
    },
    "tesi_recente": {
        "it": "Tesi discussa da meno di 24 mesi ({data}).",
        "en": "Thesis defended less than 24 months ago ({data}).",
    },
    "cambio_ente": {
        "it": "Ente diverso tra gli ultimi due lavori: da {a} ({da}) a {b} ({data}).",
        "en": "Different institution in the last two works: from {a} ({da}) to {b} ({data}).",
    },
    "fine_finanziamento": {
        "it": "Un finanziamento citato nel lavoro termina il {data}.",
        "en": "A grant cited in the work ends on {data}.",
    },
    "nessun_indizio": {"it": "Nessun indizio trovato.", "en": "No signal found."},
    # Ingresso
    "ingresso": {
        "it": "{n} requisiti indispensabili dimostrati su {m} verificabili, nessuna obiezione "
        "aperta sull'identità.",
        "en": "{n} of {m} verifiable essential requirements demonstrated, no open objection on "
        "identity.",
    },
    "turno_non_svolto": {
        "it": "Esame non completato: {perche}.",
        "en": "Examination not completed: {perche}.",
    },
    "pochi_dimostrati": {
        "it": "Dimostrati {n} requisiti indispensabili su {m}: serve almeno la metà.",
        "en": "{n} of {m} essential requirements demonstrated: at least half is needed.",
    },
    "dubbio_identita": {
        "it": "Resta un dubbio: le prove potrebbero essere di persone diverse.",
        "en": "An open doubt remains: the evidence may belong to different people.",
    },
    "esclusa_su_richiesta": {"it": "Esclusa su richiesta.", "en": "Removed on request."},
    # Limiti
    "limite_pubblicazioni": {
        "it": "Chi non pubblica paper o tesi non può comparire in questo dossier.",
        "en": "People who do not publish papers or theses cannot appear in this dossier.",
    },
    "limite_non_verificabili": {
        "it": "Requisiti non verificabili con queste fonti, da controllare di persona: {elenco}.",
        "en": "Requirements these sources cannot verify, to be checked in person: {elenco}.",
    },
    "limite_in_parte": {
        "it": "Le fonti sono adatte solo in parte a questo ruolo: per alcuni requisiti "
        "indispensabili esistono pochi lavori.",
        "en": "The sources only partly suit this role: few works exist for some essential "
        "requirements.",
    },
    "limite_poco_adatte": {
        "it": "Le fonti sono poco adatte a questo ruolo: esistono pochi lavori sui requisiti "
        "indispensabili.",
        "en": "The sources are a poor fit for this role: few works exist on the essential "
        "requirements.",
    },
    "limite_sconosciuto": {
        "it": "Non è stato possibile stimare quanto le fonti siano adatte a questo ruolo.",
        "en": "It was not possible to estimate how well the sources suit this role.",
    },
    "limite_copertura": {
        "it": "Copertura ridotta delle tesi: {archivi} non ha risposto.",
        "en": "Reduced thesis coverage: {archivi} did not respond.",
    },
    "limite_fonte": {
        "it": "La fonte \"{fonte}\" non è stata consultata per alcuni requisiti: {n} ({perche}).",
        "en": "The \"{fonte}\" source was not consulted for some requirements: {n} ({perche}).",
    },
    "limite_non_esaminate": {
        "it": "In lista ma non esaminate fino in fondo: {n}. Motivo: {perche}.",
        "en": "Shortlisted but not fully examined: {n}. Reason: {perche}.",
    },
    "limite_abbastanza": {
        "it": "ce n'erano già abbastanza di valide", "en": "enough people had already qualified"
    },
    "limite_gruppo": {
        "it": "questo tipo di ricerca ne esamina un numero massimo",
        "en": "this type of search examines a fixed maximum",
    },
    "limite_testo_completo": {
        "it": "Le prove vengono soprattutto dai riassunti: una competenza non citata lì può "
        "risultare \"non trovata\".",
        "en": "Evidence comes mostly from abstracts: a skill not mentioned there may show as "
        "\"not found\".",
    },
    "limite_parziale": {
        "it": "Dossier parziale: {perche}.",
        "en": "Partial dossier: {perche}.",
    },
    "nessuno": {
        "it": "Nessuna persona supera la soglia. Esaminate: {n}. Motivo più frequente: {perche}",
        "en": "No one meets the threshold. People examined: {n}. Most frequent reason: {perche}",
    },
    "pochi": {
        "it": "Superano la soglia {n} persone su {m} esaminate. La soglia non si abbassa per "
        "riempire il dossier.",
        "en": "People who meet the threshold: {n} of {m} examined. The threshold is never "
        "lowered to fill the dossier.",
    },
    # Redazione di riserva
    "perche_lei_riserva": {
        "it": "Requisito dimostrato: {requisito}.",
        "en": "Demonstrated requirement: {requisito}.",
    },
    "da_citare_riserva": {
        "it": "Tra le prove di questa persona è il lavoro che copre più requisiti del ruolo.",
        "en": "Among this person's evidence, it is the work that covers the most requirements.",
    },
    "senza_risposta": {
        "it": "Obiezione senza risposta: {perche}.",
        "en": "Objection left unanswered: {perche}.",
    },
    "esito_abbassato": {
        "it": "Il disaccordo resta aperto: vale l'esito più prudente.",
        "en": "The disagreement remains open: the more cautious outcome applies.",
    },
}


def frase(chiave: str, lingua: str, **valori: Any) -> str:
    voce = FRASI[chiave]
    return voce.get(lingua, voce["en"]).format(**valori).strip()
