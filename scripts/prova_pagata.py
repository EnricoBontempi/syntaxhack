"""Prove con servizi veri, per quando ci sono le chiavi. Mostra il costo massimo e chiede conferma.

  prova_pagata.py modelli   una chiamata breve per ogni modello configurato
  prova_pagata.py fonti     una ricerca, una tesi e un testo completo da OpenAlex
  prova_pagata.py scettico  10 persone inventate, 5 con un errore: quante ne trova

`--si` salta la conferma. Con LLM_MODO=coda risponde un agente esterno e non si spende.
"""

import argparse
import asyncio
import tempfile
from pathlib import Path

from app.avvio import Sistema, costruisci
from app.config import Config
from app.db import adesso
from app.fonti.http import Chi
from app.llm.client import NonSvolto
from app.modelli import Rigido

MASSIMI = {"modelli": 0.05, "fonti": 0.05, "scettico": 2.50}


class Pronto(Rigido):
    pronto: bool


async def _ricerca(s: Sistema, titolo: str) -> str:
    await s.strumenti.db.esegui(
        "INSERT INTO ricerche(id,creata,stato,modo,titolo,testo) VALUES(?,?,?,?,?,?)",
        "prova", adesso(), "finita", "completa", titolo, titolo,
    )
    return "prova"


async def modelli(s: Sistema) -> bool:
    rid, bene = await _ricerca(s, "prova dei modelli"), True
    visti: set[str] = set()
    for agente, regole in s.config.agenti.items():
        if regole["modello"] in visti:
            continue
        visti.add(regole["modello"])
        esito = await s.strumenti.modelli.chiedi(
            ricerca_id=rid, agente=agente, giro="prova", dati={"a": 1},
            compito="Prova di collegamento: rispondi con pronto = true.", schema=Pronto,
        )
        va = not isinstance(esito, NonSvolto)
        bene &= va
        print(f"{regole['modello']}: {'ok' if va else esito.motivo}")
    speso = (await s.strumenti.registro.riepilogo(rid))["speso_usd"]
    print(f"speso: {speso:.4f} $ (confrontare con la Console)")
    return bene


async def fonti(s: Sistema) -> bool:
    rid = await _ricerca(s, "prova delle fonti")
    chi = Chi(rid, "fonte_paper")
    print("chiave OpenAlex:", "presente" if s.config.chiave_openalex else "assente")
    paper = await s.strumenti.openalex.cerca(chi, "paper", [], ["machine learning"], quanti=5)
    tesi = await s.strumenti.openalex.cerca(chi, "tesi", [], ["machine learning"], quanti=5)
    print(f"paper: {len(paper)}, tesi: {len(tesi)}")
    print(f"speso: {(await s.strumenti.registro.riepilogo(rid))['speso_usd']:.4f} $")
    return bool(paper and tesi)


def approvata(config: Config, cosa: str, si: bool) -> bool:
    if config.llm_modo != "vivo" and cosa != "fonti":
        return True
    print(f"Costo massimo: {MASSIMI[cosa]:.2f} $")
    return si or input("Procedo? [s/N] ").strip().lower() == "s"


async def principale(x: argparse.Namespace, config: Config) -> bool:
    if x.cosa == "scettico":
        from scripts.prova_scettico import prova

        return await prova(config)
    with tempfile.TemporaryDirectory() as cartella:
        if config.llm_modo != "coda":
            config.dati = Path(cartella)  # la prova non sporca i dati veri
        if x.cosa == "fonti":
            config.llm_modo, config.fonti_modo = "finto", "vivo"
            config.dati = Path(cartella)
        s = await costruisci(config)
        try:
            return await (modelli(s) if x.cosa == "modelli" else fonti(s))
        finally:
            await s.chiudi()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cosa", choices=MASSIMI)
    p.add_argument("--si", action="store_true")
    x, config = p.parse_args(), Config.da_ambiente()
    if not approvata(config, x.cosa, x.si):
        raise SystemExit(1)
    raise SystemExit(0 if asyncio.run(principale(x, config)) else 1)
