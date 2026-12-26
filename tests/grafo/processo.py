"""Un processo vero che si può uccidere a metà. Lo usa test_ripresa.py."""

import asyncio
import os
import sys
from pathlib import Path

from app.avvio import costruisci
from app.config import RADICE, Config
from app.finto.copione import rispondi
from app.llm.trasporti import TrasportoFinto
from app.modelli import Requisito


async def principale(cartella: Path, quando: str, volte: int) -> None:
    """Muore alla chiamata numero `volte` dell'agente `quando` ("mai" per finire)."""
    viste = 0
    registro = open(cartella / "chiamate.txt", "a", buffering=1)  # noqa: SIM115, ASYNC230

    async def copione(d):
        nonlocal viste
        await asyncio.sleep(0.002)
        if f"{d.agente}/{d.giro}".startswith(quando):
            viste += 1
            if viste == volte:
                os._exit(9)  # come un kill -9: nessuna pulizia
        registro.write(f"{d.chiave}\n")
        return rispondi(d)

    sistema = await costruisci(
        Config(dati=cartella, senza_password=True), modelli=TrasportoFinto(copione)
    )
    e, db = sistema.esecutore, sistema.strumenti.db
    vecchia = await db.riga("SELECT id FROM ricerche")
    if vecchia:
        rid = vecchia["id"]
        await e.riprendi_tutte()
    else:
        titolo, testo = (RADICE / "esempi/cfd_turbomachinery.md").read_text("utf-8").split("\n", 1)
        rid = await e.nuova(titolo.strip("# "), testo, "completa")
    await e.aspetta(rid)
    if (await db.ricerca(rid))["stato"] == "da_confermare":
        await e.conferma(rid, await db.leggi(Requisito, rid))
        await e.aspetta(rid)
    print((await db.ricerca(rid))["stato"])
    await sistema.chiudi()


if __name__ == "__main__":
    asyncio.run(principale(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])))
