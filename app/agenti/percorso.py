"""Percorso: chi è oggi, fase di carriera, indizi di mobilità. Non vede competenza (R16)."""

from datetime import date
from typing import Any, Literal

from pydantic import Field

from app.agenti.base import Strumenti, crea_prova, oggi
from app.agenti.esame import Fascicolo
from app.agenti.unione import tesi_possibili
from app.fonti.openalex import primo_anno
from app.frasi import frase
from app.ids import id_stabile
from app.llm.client import NonSvolto
from app.modelli import Affermazione, Fase, Lavoro, Prova, Rigido
from app.regole.vietati import temi_vietati
from app.testi import normalizza

MESI_TESI_RECENTE = 24


class RispostaPercorso(Rigido):
    ruolo: str
    ruolo_lavori: list[str]
    fase: Fase
    fase_testo: str
    fase_lavori: list[str]
    vuoti: list[str] = Field(default_factory=list)


class RispostaObiezionePercorso(Rigido):
    obiezione: str
    azione: Literal["ritira", "corregge", "difende"]
    testo: str
    lavori: list[str]
    nuovo_testo: str
    nuova_fase: Fase | None


class RispostaPercorsoDopo(Rigido):
    risposte: list[RispostaObiezionePercorso]


def _giorno(testo: str) -> date | None:
    try:
        return date.fromisoformat((testo + "-12-31"[len(testo) - 4 :])[:10])
    except ValueError:
        return None


def data_leggibile(data: str) -> str:
    """Gli archivi scrivono 1 gennaio quando sanno solo l'anno."""
    return data[:4] if data.endswith("-01-01") else data


def prova_storia(f: Fascicolo, lavoro: Lavoro, testo: str) -> Prova:
    """La riga di affiliazione se c'è, altrimenti il titolo: entrambi stanno nella fonte.

    Chi firma con più enti ha più righe: vale quella con più parole in comune con `testo`.
    """
    detto = _parole(testo)
    scritte = sorted(
        (a for a in f.firma(lavoro).affiliazioni if a.strip()),
        key=lambda a: -len(_parole(a) & detto),
    )
    if lavoro.fonte == "tesi":
        # Che la tesi esista, e quando, lo mostra la sua scheda: il titolo con la data.
        return crea_prova(f.persona, lavoro, lavoro.titolo, None, "dati_tesi")
    campo = "affiliazione" if scritte else "riassunto"
    return crea_prova(f.persona, lavoro, scritte[0] if scritte else lavoro.titolo, None, campo)


def _parole(testo: str) -> set[str]:
    return {x for x in normalizza(testo).split() if len(x) > 2}


def indizi_mobilita(f: Fascicolo) -> list[tuple[str, str, Prova]]:
    """Solo fatti con una data, mai previsioni. Li calcola il codice: (testo, data, prova)."""
    indizi = []
    in_ordine = f.in_ordine()
    ora = oggi()
    tesi = next((x for x in in_ordine if x.fonte == "tesi"), None)
    if tesi and tesi.in_corso:
        testo = frase("tesi_in_corso", f.lingua, data=data_leggibile(tesi.data))
        indizi.append((testo, tesi.data, prova_storia(f, tesi, testo)))
    elif tesi and (giorno := _giorno(tesi.data)):
        mesi = (ora.year - giorno.year) * 12 + ora.month - giorno.month
        if 0 <= mesi < MESI_TESI_RECENTE:
            testo = frase("tesi_recente", f.lingua, data=data_leggibile(tesi.data))
            indizi.append((testo, tesi.data, prova_storia(f, tesi, testo)))
    con_ente = [x for x in in_ordine if any(e.nome for e in f.firma(x).enti)]
    if len(con_ente) >= 2:
        ultimo, prima = con_ente[0], con_ente[1]
        nomi_ultimo = {e.id or e.nome: e.nome for e in f.firma(ultimo).enti if e.nome}
        nomi_prima = {e.id or e.nome: e.nome for e in f.firma(prima).enti if e.nome}
        # Chi ha due affiliazioni ne alterna una e l'altra: un cambio è un ente mai visto prima.
        gia_visti = {
            e.id or e.nome for x in con_ente[1:] if x.data < ultimo.data for e in f.firma(x).enti
        }
        if not set(nomi_ultimo) & (set(nomi_prima) | gia_visti) and ultimo.data > prima.data:
            testo = frase(
                "cambio_ente", f.lingua, a=next(iter(nomi_prima.values())),
                da=data_leggibile(prima.data), b=next(iter(nomi_ultimo.values())),
                data=data_leggibile(ultimo.data),
            )
            arrivo = " ".join(nomi_ultimo.values())
            indizi.append((testo, ultimo.data, prova_storia(f, ultimo, arrivo)))
    for x in in_ordine:
        for fondo in x.finanziamenti:
            fine = _giorno(fondo.fine)
            descrizione = " - ".join(t for t in (fondo.ente, fondo.titolo) if t)
            if fine and fine > ora and descrizione:
                testo = frase("fine_finanziamento", f.lingua, data=fondo.fine)
                prova = crea_prova(f.persona, x, descrizione[:300], None, "finanziamento")
                return [*indizi, (testo, fondo.fine, prova)]
    return indizi


def id_percorso(persona_id: str, tipo: str, chiave: Any = None) -> str:
    return id_stabile("aff", persona_id, tipo, chiave)


async def esamina(s: Strumenti, f: Fascicolo) -> bool:
    storia = f.dati_storia()
    noti = {x["id"] for x in storia}

    def controlla(r: RispostaPercorso) -> list[str]:
        errori = []
        for nome, testo, citati in (
            ("ruolo", r.ruolo, r.ruolo_lavori), ("fase", r.fase_testo, r.fase_lavori),
        ):
            if not testo.strip():
                errori.append(f"{nome}: manca il testo")
            if not citati or set(citati) - noti:
                errori.append(f"{nome}: indica almeno un lavoro tra quelli ricevuti")
        if temi := temi_vietati(" ".join([r.ruolo, r.fase_testo, *r.vuoti])):
            errori.append(f"il testo tocca un tema vietato ({', '.join(temi)})")
        if r.fase == "dottorato_in_corso" and not any(x["in_corso"] for x in storia):
            errori.append("fase: nessuna tesi risulta in corso")
        return errori

    esito = await s.modelli.chiedi(
        ricerca_id=f.persona.ricerca_id, persona_id=f.persona.id, agente="percorso", giro="1",
        dati={
            "storia": storia,
            "tesi_non_unite": [
                {"titolo": f.con_nome_coperto(x), "anno": x.data[:4],
                 "enti": [e.nome for e in x.autori[0].enti]}
                for x in await tesi_possibili(s, f.persona)
            ],
        },
        compito={
            "lingua": f.nome_lingua, "oggi": oggi().isoformat(),
            "lavori_cercati_dal": str(primo_anno()),
        },
        schema=RispostaPercorso, controlla=controlla,
    )
    if isinstance(esito, NonSvolto):
        return False
    r = esito.valore
    await _salva(s, f, "ruolo", r.ruolo, r.ruolo_lavori)
    await _salva(s, f, "fase", r.fase_testo, r.fase_lavori, valore=r.fase)
    for testo, data, prova in indizi_mobilita(f):
        await s.db.salva(prova, Affermazione(
            ricerca_id=f.persona.ricerca_id, id=id_percorso(f.persona.id, "mobilita", testo),
            persona_id=f.persona.id, agente="percorso", tipo="mobilita", valore=data,
            testo=testo, prove=[prova.id],
        ))
    return True


async def _salva(
    s: Strumenti, f: Fascicolo, tipo: Literal["ruolo", "fase"], testo: str, sigle: list[str],
    *, valore: str = "", stato: Literal["attiva", "corretta", "ritirata"] = "attiva",
    versione: int = 1,
) -> None:
    prove = [prova_storia(f, f.per_sigla[k], testo) for k in dict.fromkeys(sigle)][:3]
    await s.db.salva(prove)
    await s.db.salva(Affermazione(
        ricerca_id=f.persona.ricerca_id, id=id_percorso(f.persona.id, tipo),
        persona_id=f.persona.id, agente="percorso", tipo=tipo, valore=valore,
        testo=f.salvabile(testo), prove=[p.id for p in prove], stato=stato, versione=versione,
    ))


async def percorso_di(s: Strumenti, f: Fascicolo) -> dict[str, Affermazione]:
    tutte = await s.db.leggi(Affermazione, f.persona.ricerca_id, persona_id=f.persona.id)
    return {a.tipo: a for a in tutte if a.tipo in ("ruolo", "fase")}
