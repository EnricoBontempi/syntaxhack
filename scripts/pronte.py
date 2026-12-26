"""Ricerche in prima pagina nella demo (A12).

  pronte.py elenco
  pronte.py segna ID [--nota "Not reviewed by a domain expert"]
  pronte.py togli ID
"""

import argparse
import asyncio

from app.config import Config
from app.db import Database


async def principale(x: argparse.Namespace) -> None:
    db = await Database.apri(Config.da_ambiente().dati / "talent.db")
    try:
        if x.comando == "elenco":
            for r in await db.righe("SELECT id,stato,pronta,titolo FROM ricerche ORDER BY creata"):
                print("*" if r["pronta"] else " ", r["id"], r["stato"], r["titolo"])
            return
        r = await db.ricerca(x.id)
        if r is None or r["stato"] != "finita":
            raise SystemExit("La ricerca non esiste o non è finita.")
        if x.comando == "segna":
            await db.aggiorna_ricerca(x.id, pronta=1, dati={"nota": x.nota})
        else:
            await db.aggiorna_ricerca(x.id, pronta=0)
        print("fatto")
    finally:
        await db.chiudi()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sotto = p.add_subparsers(dest="comando", required=True)
    sotto.add_parser("elenco")
    a = sotto.add_parser("segna")
    a.add_argument("id")
    a.add_argument("--nota", default="")
    sotto.add_parser("togli").add_argument("id")
    asyncio.run(principale(p.parse_args()))
