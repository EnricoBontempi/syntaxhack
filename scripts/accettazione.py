"""Prove di accettazione (contratto, sezione 7).

  accettazione.py            misura dal database e scrive docs/ACCETTAZIONE.md (solo numeri)
  accettazione.py schede     prepara in data/accettazione/ le schede da riempire a mano

A14 è "sì" solo se ogni regola R1-R28 ha almeno un test che la dichiara.
"""

import asyncio
import csv
import json
import random
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from app.config import RADICE, Config
from app.db import Database
from app.modelli import Lavoro, Persona, Unione
from app.unione.nomi import compatibili
from scripts.controlla_dossier import completi, controlla


def regole_provate() -> dict[str, list[str]]:
    trovate: dict[str, list[str]] = {f"R{n}": [] for n in range(1, 29)}
    for f in sorted((RADICE / "tests").rglob("test_*.py")):
        for blocco in re.finditer(
            r"mark\.regola\(([^)]*)\)(?:.|\n)*?def (test_\w+)", f.read_text("utf-8")
        ):
            for r in re.findall(r"R\d+", blocco.group(1)):
                trovate[r].append(blocco.group(2))
    return trovate


def minuti(eventi: list) -> float | None:
    """Dalla conferma al dossier."""
    passi = {}
    for e in eventi:
        if e["tipo"] == "passo":
            passi.setdefault(json.loads(e["dati"])["passo"], e["quando"])
    if "fonti" not in passi or "finita" not in passi:
        return None
    inizio, fine = (datetime.fromisoformat(passi[k]) for k in ("fonti", "finita"))
    return (fine - inizio).total_seconds() / 60


async def misura(config: Config) -> str:
    db = await Database.apri(config.dati / "talent.db")
    righe, prove, problemi, persone, tempi, costi = [], 0, 0, 0, [], []
    try:
        ricerche = await db.righe(
            "SELECT * FROM ricerche WHERE stato='finita' ORDER BY pronta DESC, creata")
        for r in ricerche:
            riga = await db.riga("SELECT dati FROM dossier WHERE ricerca_id=?", r["id"])
            if riga is None:
                continue
            d = json.loads(riga["dati"])
            lavori = {x.id: x for x in await db.leggi(Lavoro, r["id"])}
            n, male = controlla(d, lavori, _completi(config, d))
            eventi = await db.righe("SELECT * FROM eventi WHERE ricerca_id=?", r["id"])
            tempo = minuti(eventi)
            spesa = await db.riga(
                "SELECT SUM(COALESCE(speso_usd,0)) AS usd, MAX(stimato) AS stimato, "
                "SUM(stato='sconosciuta') AS ignote FROM spesa WHERE ricerca_id=?", r["id"])
            prove, problemi, persone = prove + n, problemi + len(male), persone + len(d["persone"])
            tempi.append(tempo or 0)
            costi.append(spesa["usd"] or 0)
            righe.append(
                f"| {r['titolo']} | {len(d['persone'])} | {d['numeri']['esaminate']} | {n} | "
                f"{len(male)} | {tempo or 0:.0f} min | {spesa['usd'] or 0:.2f} $"
                f"{' (stima)' if spesa['stimato'] else ''} | {spesa['ignote'] or 0} |")
        superati = await db.riga("SELECT COUNT(*) AS n FROM eventi WHERE tipo='superamento'")
        giorno = await db.riga(
            "SELECT MAX(t) AS usd FROM (SELECT SUM(COALESCE(speso_usd,0)) AS t FROM spesa "
            "WHERE stimato=0 GROUP BY giorno)")
        vecchie = await db.riga(
            "SELECT COUNT(*) AS n FROM ricerche WHERE creata < datetime('now','-90 days')")
        a2 = await copertura(db, config.dati / "attesi", ricerche)
        unioni = [u for r in ricerche for u in await db.leggi(Unione, r["id"])]
    finally:
        await db.chiudi()
    regole = regole_provate()
    mancano = [r for r, t in regole.items() if not t]
    tetto = config.limiti["ricerca"]["completa"]["usd"]

    def si(bene: bool) -> str:
        return "sì" if bene else "**no**"

    voci = [
        ("A1", "Candidati che il team contatterebbe", "da fare", "Lo giudica il team: schede"),
        ("A2", "Nomi attesi raccolti e in lista", *a2),
        ("A3", "Affermazioni con link, estratto e date",
         si(problemi == 0 and prove > 0), f"{prove} prove, {problemi} problemi"),
        ("A4", "Estratti ritrovati nella fonte (parte automatica)", si(problemi == 0),
         "Che l'estratto sostenga l'affermazione lo giudica una persona: schede"),
        ("A7", "Tempo dalla conferma al dossier, massimo 45 minuti",
         si(bool(tempi) and sum(t <= 45 for t in tempi) >= 0.8 * len(tempi)),
         ", ".join(f"{t:.0f}" for t in tempi) + " minuti"),
        ("A8", f"Tetto per ricerca, {tetto:.0f} $", si(all(c <= tetto for c in costi)),
         f"massimo {max(costi, default=0):.2f} $"),
        ("A9", "Tetto giornaliero, 36 $", si((giorno["usd"] or 0) <= 36),
         f"spesa vera massima in un giorno: {giorno['usd'] or 0:.2f} $"),
        ("A11", "Superamenti dei tetti", si(superati["n"] == 0), str(superati["n"])),
        ("A14", "Regole R1-R28 con almeno un test", si(not mancano),
         f"mancano: {', '.join(mancano)}" if mancano else
         f"{sum(len(t) for t in regole.values())} dichiarazioni nei test"),
        ("A15", "Ricerche più vecchie di 90 giorni", si(vecchie["n"] == 0), str(vecchie["n"])),
    ]
    certe = sum(u.esito == "certa" for u in unioni)
    return "\n".join([
        "# Prove di accettazione", "",
        "Pagina scritta da `scripts/accettazione.py`. Solo numeri, nessun nome.", "",
        "## Misure automatiche", "", "| | Criterio | Esito | Misura |", "|---|---|---|---|",
        *(f"| **{a}** | {b} | {c} | {d} |" for a, b, c, d in voci), "",
        "## Ricerche", "",
        "| Ruolo | Nel dossier | Esaminate | Prove | Problemi | Tempo | Costo | Costi ignoti |",
        "|---|---|---|---|---|---|---|---|", *righe, "",
        f"Unioni nelle ricerche: {certe} certe, "
        f"{sum(u.esito == 'probabile' for u in unioni)} probabili.", "",
        "## Regole", "", "| Regola | Test |", "|---|---|",
        *(f"| {r} | {', '.join(f'`{t}`' for t in sorted(set(v))[:3]) or '**nessuno**'}"
          f"{' e altri ' + str(len(set(v)) - 3) if len(set(v)) > 3 else ''} |"
          for r, v in regole.items()), "",
    ])


def _attesi(cartella: Path) -> list[list[str]]:
    righe = [f.read_text("utf-8").splitlines() for f in sorted(cartella.glob("*.txt"))]
    return [[x.strip() for x in r if x.strip()] for r in righe if any(x.strip() for x in r)]


async def copertura(db: Database, cartella: Path, ricerche: list) -> tuple[str, str]:
    """A2: data/attesi/NOME.txt. Prima riga: il titolo del ruolo. Poi un nome per riga."""
    esiti, bene = [], True
    for testa, *nomi in _attesi(cartella):
        ricerca = next((r for r in ricerche if r["titolo"].casefold() == testa.casefold()), None)
        if ricerca is None or not nomi:
            continue
        persone = await db.leggi(Persona, ricerca["id"])
        trovati = [[p for p in persone if compatibili(n, p.nome)] for n in nomi]
        raccolti = sum(bool(t) for t in trovati)
        in_lista = sum(any(p.stato != "esclusa" for p in t) for t in trovati)
        bene &= raccolti >= 0.6 * len(nomi) and in_lista >= 0.4 * len(nomi)
        esiti.append(f"{testa}: {raccolti} raccolti e {in_lista} in lista su {len(nomi)}")
    if not esiti:
        return "da fare", "Mancano i nomi scritti dal team in `data/attesi/`"
    return "sì" if bene else "**no**", "; ".join(esiti)


def _completi(config: Config, d: dict) -> dict[str, str]:
    with sqlite3.connect(f"file:{config.dati / 'talent.db'}?mode=ro", uri=True) as c:
        return completi(c, d)


async def schede(config: Config) -> None:
    """Campioni casuali ma ripetibili: chi giudica apre il link e scrive sì o no."""
    cartella = config.dati / "accettazione"
    db = await Database.apri(config.dati / "talent.db")
    caso, candidati, estratti, unioni = random.Random(7), [], [], []
    try:
        for r in await db.righe("SELECT * FROM ricerche WHERE stato='finita'"):
            riga = await db.riga("SELECT dati FROM dossier WHERE ricerca_id=?", r["id"])
            if riga is None:
                continue
            for p in json.loads(riga["dati"])["persone"]:
                candidati.append([r["titolo"], p["posto"], p["nome"], "", ""])
                estratti += [
                    [r["titolo"], p["nome"], q["testo"], q["esito"], x["estratto"], x["url"], ""]
                    for q in p["requisiti"] for x in p["prove"] if x["id"] in q["prove"]
                ]
            unioni += [
                [r["titolo"], u.esito, u.profilo_a, u.profilo_b,
                 ", ".join(i.tipo for i in u.indizi), ""]
                for u in await db.leggi(Unione, r["id"]) if u.esito != "separati"
            ]
    finally:
        await db.chiudi()
    caso.shuffle(estratti)
    caso.shuffle(unioni)
    _scrivi(cartella / "A1_candidati.csv", ["ruolo", "posto", "nome", "contatterei (sì/no)",
                                            "perché"], candidati)
    _scrivi(cartella / "A4_estratti.csv", ["ruolo", "nome", "requisito", "esito", "estratto",
                                           "link", "sostiene l'esito (sì/no)"], estratti[:50])
    _scrivi(cartella / "A5_unioni.csv", ["ruolo", "esito", "profilo a", "profilo b", "indizi",
                                         "stessa persona (sì/no)"], unioni[:30])
    print(f"schede in {cartella}")


def _scrivi(file: Path, testa: list[str], righe: list[list]) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([testa, *righe])


if __name__ == "__main__":
    configurazione = Config.da_ambiente()
    if sys.argv[1:] == ["schede"]:
        asyncio.run(schede(configurazione))
    else:
        testo = asyncio.run(misura(configurazione))
        (RADICE / "docs/ACCETTAZIONE.md").write_text(testo, "utf-8")
        print(testo.split("## Regole")[0])
        sys.exit(1 if any(not t for t in regole_provate().values()) else 0)
