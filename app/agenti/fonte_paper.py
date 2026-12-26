"""Agente della fonte "paper": cerca su OpenAlex, senza giudicare le persone."""

from collections import defaultdict
from itertools import combinations

from app.agenti.base import Strumenti, recente, requisiti_attivi, tocca
from app.agenti.fonte_comune import fondi, salva_stati
from app.fonti.http import Chi
from app.fonti.openalex import MASSIMO_AUTORI
from app.fonti.strumenti import Compito, esegui
from app.modelli import Lavoro, Persona

AUTORI_DA_APPROFONDIRE = 200
AUTORI_PER_RICHIESTA = 10
TESI_SENZA_ID = 25


async def cerca(s: Strumenti, ricerca_id: str) -> dict[str, str]:
    ricerca = await s.db.ricerca(ricerca_id)
    assert ricerca is not None
    requisiti = await requisiti_attivi(s, ricerca_id)
    chi = Chi(ricerca_id, "fonte_paper")
    lavori: dict[str, Lavoro] = {}

    async def per_requisito(r, ordine):
        trovati = await s.openalex.cerca(chi, "paper", r.contesto, r.termini, ordine=ordine)
        if not trovati and r.contesto:
            trovati = await s.openalex.cerca(chi, "paper", [], r.termini, ordine=ordine)
        return trovati

    compiti = [
        Compito(f"{r.id}|{ordine}", lambda r=r, ordine=ordine: per_requisito(r, ordine))
        for r in requisiti
        for ordine in ("rilevanza", "data")
    ]
    # Lavori che toccano due requisiti insieme: sono i più vicini al ruolo.
    centrali = [r for r in requisiti if r.tipo == "indispensabile"][:4]
    compiti += [
        Compito(
            f"{a.id}|insieme|{b.id}",
            lambda a=a, b=b: s.openalex.cerca(
                chi, "paper", a.contesto, a.termini, insieme=b.termini
            ),
        )
        for a, b in combinations(centrali, 2)
    ]
    frase = ". ".join([ricerca["titolo"], *(r.testo for r in centrali)])
    compiti.append(
        Compito("significato", lambda: s.openalex.cerca_significato(chi, frase))
    )
    esiti = await esegui(compiti)
    for e in esiti:
        if e.stato == "ok":
            parti = e.id.split("|")
            suoi = [] if e.id == "significato" else [parti[0], *parti[2:]]
            fondi(lavori, (x for x in e.valore if len(x.autori) <= MASSIMO_AUTORI), suoi)

    # Per chi sembra promettente, gli altri lavori recenti: servono a percorso e scettico.
    meriti: dict[str, set[str]] = defaultdict(set)
    ultimi: dict[str, str] = defaultdict(str)
    indispensabili = {r.id for r in requisiti if r.tipo == "indispensabile"}
    for x in lavori.values():
        suoi = {r.id for r in requisiti if r.id in indispensabili and tocca(x, r)}
        for a in x.autori:
            if a.id_autore and (a.posizione == "primo" or a.corrispondente):
                meriti[a.id_autore] |= suoi
                ultimi[a.id_autore] = max(ultimi[a.id_autore], x.data)
    scelti = sorted(
        (i for i in meriti if meriti[i] and recente(ultimi[i])),
        key=lambda i: (-len(meriti[i]), -int(ultimi[i][:4]), i),
    )[:AUTORI_DA_APPROFONDIRE]
    for x in await lavori_degli_autori(s, chi, scelti):
        fondi(lavori, [x], [])
    await s.db.salva(lavori.values())
    return await salva_stati(s, ricerca_id, "paper", requisiti, esiti, lavori.values())


async def lavori_degli_autori(
    s: Strumenti, chi: Chi, autori: list[str], per_volta: int = AUTORI_PER_RICHIESTA
) -> list[Lavoro]:
    esiti = await esegui(
        [
            Compito(
                f"{i:04d}",
                lambda blocco=autori[i : i + per_volta]: s.openalex.lavori_di(
                    chi, "paper", blocco
                ),
            )
            for i in range(0, len(autori), per_volta)
        ]
    )
    return [
        x for e in esiti if e.stato == "ok" for x in e.valore if len(x.autori) <= MASSIMO_AUTORI
    ]


async def completa(s: Strumenti, ricerca_id: str, tesi: list[Lavoro]) -> list[str]:
    """Paper degli autori di tesi: per id quando c'è, altrimenti per nome.

    Trovare un paper non lo attribuisce a nessuno: decide solo la regola di unione.
    """
    chi = Chi(ricerca_id, "fonte_paper")
    ids = list(dict.fromkeys(i for x in tesi if (i := x.autori[0].id_autore)))
    trovati = await lavori_degli_autori(s, chi, ids)
    senza = [x for x in tesi if not x.autori[0].id_autore][:TESI_SENZA_ID]
    esiti = await esegui(
        [
            Compito(x.id, lambda x=x: s.openalex.cerca_firma(chi, x.autori[0].nome))
            for x in senza
        ]
    )
    trovati += [
        y for e in esiti if e.stato == "ok" for y in e.valore if len(y.autori) <= MASSIMO_AUTORI
    ]
    noti = {x.id: x for x in await s.db.leggi(Lavoro, ricerca_id)}
    await s.db.salva([x for x in trovati if x.id not in noti])
    per_nome = [
        a.id_autore
        for e in esiti if e.stato == "ok"
        for y in e.valore
        for a in y.autori
        if a.id_autore and _stesso_nome(a.nome, next(t for t in senza if t.id == e.id))
    ]
    return list(dict.fromkeys([*ids, *per_nome]))


async def storia_intera(s: Strumenti, ricerca_id: str, persone: list[Persona]) -> int:
    """Tutti i paper di chi verrà letto: una risposta con molti autori si ferma ai più recenti
    e perde gli anni che collegano un paper alla tesi."""
    ids = list(dict.fromkeys(i for p in persone for i in p.profili if i.startswith("A")))
    trovati = await lavori_degli_autori(s, Chi(ricerca_id, "fonte_paper"), ids, 2)
    noti = {x.id for x in await s.db.leggi(Lavoro, ricerca_id)}
    nuovi = {x.id: x for x in trovati if x.id not in noti}
    await s.db.salva(nuovi.values())
    return len(nuovi)


def _stesso_nome(nome: str, tesi: Lavoro) -> bool:
    from app.unione.nomi import compatibili

    return compatibili(nome, tesi.autori[0].nome)
