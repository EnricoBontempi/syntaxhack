"""Parti comuni ai due agenti delle fonti: somma dei risultati e stato per requisito."""

from collections import defaultdict
from collections.abc import Iterable

from app.agenti.base import Strumenti
from app.fonti.strumenti import Esito
from app.ids import id_stabile
from app.modelli import Fonte, Lavoro, Requisito, StatoRequisito
from app.regole.esiti import stato_fonte


def fondi(esistenti: dict[str, Lavoro], nuovi: Iterable[Lavoro], requisiti: list[str]) -> None:
    """Aggiunge i lavori trovati e ricorda quale requisito li ha trovati."""
    for x in nuovi:
        vecchio = esistenti.get(x.id, x)
        esistenti[x.id] = vecchio.model_copy(
            update={"requisiti": sorted({*vecchio.requisiti, *requisiti})}
        )


async def salva_stati(
    s: Strumenti,
    ricerca_id: str,
    fonte: Fonte,
    requisiti: list[Requisito],
    esiti: list[Esito],
    lavori: Iterable[Lavoro],
) -> dict[str, str]:
    """`esiti` ha id "requisito|variante". Basta una ricerca riuscita perché sia consultata."""
    per_requisito: dict[str, list[Esito]] = defaultdict(list)
    for e in esiti:
        per_requisito[e.id.split("|")[0]].append(e)
    conta: dict[str, int] = defaultdict(int)
    for x in lavori:
        for r in x.requisiti:
            conta[r] += 1
    righe = []
    for r in requisiti:
        suoi = per_requisito[r.id]
        cercata = any(e.stato == "ok" for e in suoi)
        errore = not cercata and any(e.stato == "errore" for e in suoi)
        righe.append(
            StatoRequisito(
                ricerca_id=ricerca_id,
                id=id_stabile("sta", ricerca_id, r.id, fonte),
                requisito_id=r.id,
                fonte=fonte,
                stato=stato_fonte(prove=conta[r.id] if cercata else 0, cercata=cercata,
                                  errore=errore),
                motivo="" if cercata else next((e.motivo for e in suoi if e.motivo), ""),
                lavori=conta[r.id],
            )
        )
        await s.db.evento(
            ricerca_id, "fonte", fonte=fonte, requisito=r.id, stato=righe[-1].stato,
            lavori=conta[r.id],
        )
    await s.db.salva(righe)
    return {x.requisito_id: x.stato for x in righe}
