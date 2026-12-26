"""I dati del prodotto (roadmap, sezione 3). Nessun campo per voti, percentuali o punteggi."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Fonte = Literal["paper", "tesi"]
FONTI: tuple[Fonte, ...] = ("paper", "tesi")
StatoFonte = Literal["trovato", "non_trovato", "errore", "non_cercato"]
ValoreEsito = Literal["dimostrato", "parziale", "non_trovato"]
TipoRequisito = Literal["indispensabile", "secondario"]
Agente = Literal[
    "requisiti", "fonte_paper", "fonte_tesi", "unione", "scrematura",
    "competenza", "percorso", "scettico", "redazione",
]
Fase = Literal[
    "dottorato_in_corso", "post_dottorato", "ricerca", "docenza", "industria", "non_chiara"
]
MotivoTurno = Literal[
    "tetto_agente", "tetto_persona", "tetto_ricerca", "tetto_giorno",
    "fermata", "non_valida", "rifiuto", "errore", "interrotto",
]
Testo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Rigido(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Riga(Rigido):
    """Riga salvata: appartiene a una ricerca e ha un id stabile."""

    ricerca_id: str
    id: str


class Requisito(Riga):
    ordine: int = 0
    testo: Testo
    citazione: str = ""  # vuota se il requisito l'ha aggiunto l'utente
    tipo: TipoRequisito
    verificabile: bool
    perche_no: str = ""
    termini: list[str] = Field(default_factory=list, max_length=8)
    contesto: list[str] = Field(default_factory=list, max_length=4)
    rifiutato: bool = False
    motivo_rifiuto: str = ""


class Ente(Rigido):
    id: str = ""
    nome: str = ""
    paese: str = ""  # dell'ente, due lettere; mai della persona


class Autore(Rigido):
    nome: str
    id_autore: str = ""
    orcid: str = ""
    posizione: Literal["primo", "medio", "ultimo"] = "medio"
    corrispondente: bool = False
    enti: list[Ente] = Field(default_factory=list)
    affiliazioni: list[str] = Field(default_factory=list)


class Finanziamento(Rigido):
    ente: str = ""
    titolo: str = ""
    fine: str = ""


class Lavoro(Riga):
    fonte: Fonte
    tipo: str = ""
    titolo: str
    data: str = ""
    url: str
    doi: str = ""
    testo: str = ""
    lingua: str = ""
    temi: list[str] = Field(default_factory=list)
    ha_xml: bool = False
    arxiv: str = ""
    relatori: list[str] = Field(default_factory=list)
    in_corso: bool = False
    autori: list[Autore] = Field(default_factory=list)
    finanziamenti: list[Finanziamento] = Field(default_factory=list)
    requisiti: list[str] = Field(default_factory=list)  # ricerche che l'hanno trovato
    data_lettura: str


class PeriodoEnte(Rigido):
    id: str = ""
    nome: str
    paese: str = ""
    dal: str = ""
    al: str = ""


class Persona(Riga):
    nome: str
    profili: list[str] = Field(default_factory=list)
    firme: dict[str, int] = Field(default_factory=dict)  # lavoro -> posto tra gli autori
    lavori_dubbi: list[str] = Field(default_factory=list)  # profilo incoerente: non fanno da prova
    orcid: str = ""
    enti: list[PeriodoEnte] = Field(default_factory=list)
    ultimo_lavoro: str = ""
    stato: Literal["raccolta", "esclusa", "in_lista", "valida", "non_valida"] = "raccolta"
    motivo: str = ""
    ordine: int | None = None


TipoIndizio = Literal["orcid", "lavoro_citato", "ente", "coautori_o_relatore", "tema", "anni"]


class Indizio(Rigido):
    tipo: TipoIndizio
    a: str
    b: str


class Unione(Riga):
    persona_id: str
    profilo_a: str
    profilo_b: str
    esito: Literal["certa", "probabile", "separati"]
    indizi: list[Indizio] = Field(default_factory=list)
    segnalata: bool = False
    nota: str = ""


class Prova(Riga):
    """R6: link, estratto, data della fonte e data di lettura ci sono sempre."""

    persona_id: str
    lavoro_id: str
    requisito_id: str | None = None
    campo: Literal["riassunto", "testo_completo", "affiliazione", "finanziamento", "dati_tesi"]
    estratto: Testo
    url: Testo
    data_fonte: Testo
    data_lettura: Testo
    posizione: Literal["primo", "corrispondente", "altro"]


TipoAffermazione = Literal["esito", "ruolo", "fase", "mobilita", "perche_lei", "da_citare"]


class Affermazione(Riga):
    persona_id: str
    agente: Agente
    tipo: TipoAffermazione
    requisito_id: str | None = None
    esito: ValoreEsito | None = None
    valore: str = ""  # fase di carriera o data dell'indizio
    testo: str
    prove: list[str] = Field(default_factory=list)
    stato: Literal["attiva", "corretta", "ritirata"] = "attiva"
    versione: int = 1


class Parere(Riga):
    persona_id: str
    giro: int
    oggetto: str  # requisito_id oppure "identita"
    valore: Literal["confermo", "contesto", "non_posso_stabilirlo"]
    motivo: Testo


class Risposta(Rigido):
    azione: Literal["ritira", "corregge", "difende"]
    testo: str
    prove: list[str] = Field(default_factory=list)


class Obiezione(Riga):
    persona_id: str
    scambio: Literal[1, 2]
    verso: Literal["competenza", "percorso"]
    oggetto: str  # affermazione_id oppure "identita"
    motivo: Testo
    esito_proposto: ValoreEsito | None = None
    risposta: Risposta | None = None
    stato: Literal["aperta", "risolta"] = "aperta"
    chiusura: str = ""


class Richiesta(Riga):
    persona_id: str
    scambio: Literal[1, 2]
    fonte: Fonte
    requisito_id: str
    cosa: Testo
    termini: list[str] = Field(default_factory=list)
    prove: list[str] = Field(default_factory=list)
    stato: StatoFonte = "non_cercato"
    motivo: str = ""


class Turno(Riga):
    persona_id: str | None = None
    agente: Agente
    giro: str
    stato: Literal["svolto", "non_svolto"]
    motivo: MotivoTurno | None = None
    inizio: str
    fine: str
    ms: int | None = None  # misurato; vuoto se la risposta era già in archivio
    tentativi: int = 0  # richieste partite davvero verso il modello


class StatoRequisito(Riga):
    """R9: per ogni requisito e fonte, lo stato della ricerca."""

    requisito_id: str
    fonte: Fonte
    stato: StatoFonte
    motivo: str = ""
    lavori: int = 0
