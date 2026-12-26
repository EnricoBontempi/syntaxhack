"""Competenza: un esito motivato per ogni requisito. Non vede il lavoro di percorso (R16)."""

from typing import Any, Literal

from pydantic import Field

from app.agenti.base import ProvaCitata, Strumenti, controlla_prova, risolvi_prova
from app.agenti.esame import Fascicolo
from app.ids import id_stabile
from app.llm.client import NonSvolto
from app.modelli import Affermazione, Prova, Rigido, ValoreEsito
from app.regole.esiti import limita_per_posizione
from app.regole.vietati import temi_vietati


class EsitoLetto(Rigido):
    requisito: str
    esito: ValoreEsito
    motivo: str
    prove: list[ProvaCitata] = Field(default_factory=list)


class RispostaCompetenza(Rigido):
    esiti: list[EsitoLetto]


class RispostaObiezione(Rigido):
    obiezione: str
    azione: Literal["ritira", "corregge", "difende"]
    testo: str
    esito: ValoreEsito
    prove: list[ProvaCitata] = Field(default_factory=list)


class RispostaCompetenzaDopo(Rigido):
    risposte: list[RispostaObiezione]
    revisioni: list[EsitoLetto]


def _errori_esito(
    e: EsitoLetto | RispostaObiezione, nome: str, lavori: dict[str, Any],
    altri: dict[str, str] | None = None,
) -> list[str]:
    errori = []
    if e.esito != "non_trovato" and not e.prove:
        errori.append(f"{nome}: un esito \"{e.esito}\" richiede almeno una prova")
    if len(e.prove) > 3:
        errori.append(f"{nome}: massimo 3 prove")
    errori += [f"{nome}: {x}" for p in e.prove if (x := controlla_prova(p, lavori, altri))]
    testo = e.motivo if isinstance(e, EsitoLetto) else e.testo
    if not testo.strip():
        errori.append(f"{nome}: manca il motivo")
    if temi := temi_vietati(testo):
        errori.append(f"{nome}: il motivo tocca un tema vietato ({', '.join(temi)})")
    return errori


def id_esito(persona_id: str, requisito_id: str) -> str:
    return id_stabile("aff", persona_id, "esito", requisito_id)


async def esamina(s: Strumenti, f: Fascicolo) -> bool:
    lavori = {k: x for k, x in f.per_sigla.items() if x in f.scelti}

    def controlla(r: RispostaCompetenza) -> list[str]:
        errori = []
        attesi = sorted(f.sigle_r.a_id)
        if sorted(e.requisito for e in r.esiti) != attesi:
            errori.append("ogni requisito va trattato una volta: " + ", ".join(attesi))
        for e in r.esiti:
            errori += _errori_esito(e, e.requisito, lavori)
        return errori

    esito = await s.modelli.chiedi(
        ricerca_id=f.persona.ricerca_id, persona_id=f.persona.id, agente="competenza", giro="1",
        dati={"lavori": f.dati_lavori(), "estratti_gia_trovati": f.dati_estratti()},
        compito={"lingua": f.nome_lingua, "requisiti": f.dati_requisiti()},
        schema=RispostaCompetenza, controlla=controlla,
    )
    if isinstance(esito, NonSvolto):
        return False
    for e in esito.valore.esiti:
        await salva_esito(s, f, f.sigle_r.a_id[e.requisito], e.esito, e.motivo, e.prove)
    return True


async def salva_esito(
    s: Strumenti, f: Fascicolo, requisito_id: str, esito: ValoreEsito, motivo: str,
    citate: list[ProvaCitata], *, prove_nuove: list[Prova] | None = None,
    stato: Literal["attiva", "corretta", "ritirata"] = "attiva",
) -> Affermazione:
    """Prove e affermazione. La regola sulla firma la applica il codice."""
    per_sigla = f.per_sigla
    prove = [] if esito == "non_trovato" else [
        risolvi_prova(f.persona, per_sigla[p.lavoro], p.estratto, requisito_id, prove_nuove or [])
        for p in citate
    ]
    await s.db.salva(prove)
    id_ = id_esito(f.persona.id, requisito_id)
    vecchia = await s.db.leggi_uno(Affermazione, f.persona.ricerca_id, id_)
    affermazione = Affermazione(
        ricerca_id=f.persona.ricerca_id, id=id_, persona_id=f.persona.id, agente="competenza",
        tipo="esito", requisito_id=requisito_id,
        esito=limita_per_posizione(esito, [p.posizione for p in prove]),
        testo=f.salvabile(motivo), prove=list(dict.fromkeys(p.id for p in prove)), stato=stato,
        versione=vecchia.versione + 1 if vecchia and stato != "attiva" else 1,
    )
    await s.db.salva(affermazione)
    return affermazione


async def esiti_di(s: Strumenti, f: Fascicolo) -> dict[str, Affermazione]:
    """Requisito -> affermazione."""
    tutte = await s.db.leggi(Affermazione, f.persona.ricerca_id, persona_id=f.persona.id)
    return {a.requisito_id: a for a in tutte if a.tipo == "esito" and a.requisito_id}
