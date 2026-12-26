"""Toglie una persona da ogni dato salvato e impedisce che torni (R28, A13).

  rimuovi.py "Nome Cognome" [--ente "Università"] [--orcid 0000-…] [--autore A…]

Va eseguito dove stanno i dati (online: `fly ssh console`). Non stampa il nome.
"""

import argparse
import asyncio

from app.config import Config
from app.db import Database
from app.privacy import RicercaInCorso, rimuovi


async def principale(x: argparse.Namespace) -> None:
    config = Config.da_ambiente()
    db = await Database.apri(config.dati / "talent.db")
    try:
        conti = await rimuovi(
            db, config.dati, x.nome, id_autori=x.autore, orcid=x.orcid, enti=x.ente
        )
        print("Removed:", ", ".join(f"{v} {k}" for k, v in conti.items()))
        print("The person is on the exclusion list and will not come back.")
    except RicercaInCorso:
        raise SystemExit(
            "A search is running. The person is already on the exclusion list; stop the search or "
            "wait for it to end, then run this command again to delete the stored data."
        ) from None
    finally:
        await db.chiudi()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("nome")
    p.add_argument("--ente", action="append", default=[])
    p.add_argument("--orcid", default="")
    p.add_argument("--autore", action="append", default=[])
    asyncio.run(principale(p.parse_args()))
