"""Agente della fonte "tesi": OpenAlex e HAL insieme, più le tesi in corso di theses.fr."""

from itertools import combinations

from app.agenti.base import Strumenti, requisiti_attivi
from app.agenti.fonte_comune import fondi, salva_stati
from app.fonti import hal, theses_fr
from app.fonti.http import Chi
from app.fonti.strumenti import Compito, Esito, esegui
from app.modelli import Lavoro
from app.unione.regole import unisci_doppioni

TEMPO_THESES_FR = 60.0  # è un'aggiunta, e spesso è lenta
ARCHIVI = ("openalex", "hal", "theses_fr")


async def cerca(s: Strumenti, ricerca_id: str) -> dict[str, str]:
    requisiti = await requisiti_attivi(s, ricerca_id)
    chi = Chi(ricerca_id, "fonte_tesi")

    async def openalex(r, ordine):
        quanti = 100 if ordine == "rilevanza" else 50
        trovate = await s.openalex.cerca(
            chi, "tesi", r.contesto, r.termini, ordine=ordine, quanti=quanti
        )
        if not trovate and r.contesto:
            trovate = await s.openalex.cerca(
                chi, "tesi", [], r.termini, ordine=ordine, quanti=quanti
            )
        return trovate

    compiti = [
        Compito(f"{r.id}|openalex|{o}", lambda r=r, o=o: openalex(r, o))
        for r in requisiti for o in ("rilevanza", "data")
    ]
    centrali = [r for r in requisiti if r.tipo == "indispensabile"][:4]
    compiti += [
        Compito(
            f"{a.id}|openalex|insieme|{b.id}",
            lambda a=a, b=b: s.openalex.cerca(
                chi, "tesi", a.contesto, a.termini, insieme=b.termini, quanti=50
            ),
        )
        for a, b in combinations(centrali, 2)
    ]
    compiti += [
        Compito(f"{r.id}|hal", lambda r=r: hal.cerca(s.fonti, chi, r.contesto, r.termini))
        for r in requisiti
    ]
    compiti += [
        Compito(
            f"{r.id}|theses_fr",
            lambda r=r: theses_fr.in_corso(s.fonti, chi, r.contesto, r.termini),
            TEMPO_THESES_FR,
        )
        for r in requisiti if r.tipo == "indispensabile"
    ]
    esiti = await esegui(compiti)
    lavori: dict[str, Lavoro] = {}
    for e in esiti:
        if e.stato == "ok":
            parti = e.id.split("|")
            fondi(lavori, e.valore, [parti[0], *parti[3:]])
    tesi = unisci_doppioni(lavori.values())
    await s.db.salva(tesi)
    guasti = archivi_guasti(esiti)
    await s.db.aggiorna_ricerca(ricerca_id, dati={"archivi_guasti": guasti})
    # theses.fr è un'aggiunta: da sola non basta a dire che la fonte è stata consultata.
    principali = [e for e in esiti if "|theses_fr" not in e.id or (e.stato == "ok" and e.valore)]
    return await salva_stati(s, ricerca_id, "tesi", requisiti, principali, tesi)


def archivi_guasti(esiti: list[Esito]) -> list[str]:
    """Archivi che non hanno risposto a nessuna ricerca: il dossier lo dice."""
    guasti = []
    for archivio in ARCHIVI:
        suoi = [e for e in esiti if e.id.split("|")[1] == archivio]
        if suoi and all(e.stato == "errore" for e in suoi):
            guasti.append(archivio)
    return guasti


async def completa(s: Strumenti, ricerca_id: str, autori: list[str]) -> None:
    """Tesi di chi è stato trovato nei paper."""
    chi = Chi(ricerca_id, "fonte_tesi")
    esiti = await esegui(
        [
            Compito(
                f"{i:04d}",
                lambda blocco=autori[i : i + 25]: s.openalex.lavori_di(chi, "tesi", blocco),
            )
            for i in range(0, len(autori), 25)
        ]
    )
    note = {x.id: x for x in await s.db.leggi(Lavoro, ricerca_id) if x.fonte == "tesi"}
    nuove = [
        x for e in esiti if e.stato == "ok" for x in e.valore
        if x.id not in note and x.autori[0].id_autore in autori
    ]
    tutte = unisci_doppioni([*note.values(), *nuove])
    await s.db.salva([x for x in tutte if x.id in {n.id for n in nuove}])
