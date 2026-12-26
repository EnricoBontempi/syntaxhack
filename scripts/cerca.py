"""Una ricerca da riga di comando, senza interfaccia.

  cerca.py nuova esempi/cfd_turbomachinery.md [--modo completa] [--conferma]
  cerca.py riprendi            riprende le ricerche interrotte
  cerca.py esporta ID CARTELLA dossier in JSON e Markdown, fuori dalla repo

La job description è un file Markdown con il titolo sulla prima riga. Senza --conferma mostra
i requisiti e si ferma: la ricerca parte solo dopo la conferma di una persona.
"""

import argparse
import asyncio
import json
import logging
from pathlib import Path

from app import esporta
from app.avvio import Sistema, costruisci
from app.config import RADICE, Config
from app.modelli import Requisito


async def _requisiti(s: Sistema, rid: str) -> list[Requisito]:
    requisiti = sorted(await s.strumenti.db.leggi(Requisito, rid), key=lambda r: r.ordine)
    for r in requisiti:
        segno = "rifiutato" if r.rifiutato else r.tipo if r.verificabile else "non verificabile"
        print(f"  [{segno}] {r.testo}  {', '.join(r.termini)}")
    return requisiti


async def _segui(s: Sistema, rid: str) -> None:
    await s.esecutore.aspetta(rid)
    r = await s.strumenti.db.ricerca(rid)
    assert r is not None
    print(f"{rid}: {r['stato']} {r['dati'].get('motivo_stop', '')}")


async def principale(x: argparse.Namespace) -> None:
    s = await costruisci(Config.da_ambiente())
    db = s.strumenti.db
    try:
        if x.comando == "nuova":
            titolo, testo = x.file.read_text("utf-8").split("\n", 1)
            rid = await s.esecutore.nuova(titolo.strip("# "), testo.strip(), x.modo)
            print(f"ricerca {rid}", flush=True)
            await _segui(s, rid)
            requisiti = await _requisiti(s, rid)
            ricerca = await db.ricerca(rid)
            print("fonti:", json.dumps(ricerca["dati"].get("fonti"), ensure_ascii=False),
                  flush=True)
            if x.conferma and ricerca["stato"] == "da_confermare":
                await s.esecutore.conferma(rid, requisiti)
                await _segui(s, rid)
        elif x.comando == "conferma":
            await s.esecutore.conferma(x.id, await _requisiti(s, x.id))
            await _segui(s, x.id)
        elif x.comando == "riprendi":
            attive = [r["id"] for r in await db.righe(
                "SELECT id FROM ricerche WHERE stato IN ('requisiti','in_corso')")]
            await s.esecutore.riprendi_tutte()
            await asyncio.gather(*(_segui(s, rid) for rid in attive))
        else:
            cartella = x.cartella.resolve()
            if cartella.is_relative_to(RADICE) and not cartella.is_relative_to(RADICE / "data"):
                raise SystemExit("I dossier contengono nomi veri: scegli una cartella fuori "
                                 "dalla repo.")
            cartella.mkdir(parents=True, exist_ok=True)
            riga = await db.riga("SELECT dati FROM dossier WHERE ricerca_id=?", x.id)
            if riga is None:
                raise SystemExit("Questa ricerca non ha un dossier.")
            d = json.loads(riga["dati"])
            (cartella / f"{x.id}.json").write_text(
                json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
            (cartella / f"{x.id}.md").write_text(esporta.markdown(d), "utf-8")
            print(f"{len(d['persone'])} persone in {cartella}")
    finally:
        await s.chiudi()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sotto = p.add_subparsers(dest="comando", required=True)
    a = sotto.add_parser("nuova")
    a.add_argument("file", type=Path)
    a.add_argument("--modo", choices=("completa", "demo"), default="completa")
    a.add_argument("--conferma", action="store_true", help="hai già letto i requisiti")
    sotto.add_parser("conferma").add_argument("id")
    sotto.add_parser("riprendi")
    b = sotto.add_parser("esporta")
    b.add_argument("id")
    b.add_argument("cartella", type=Path)
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(principale(p.parse_args()))


if __name__ == "__main__":
    main()
