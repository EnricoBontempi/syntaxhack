"""Un OpenAlex, un HAL, un theses.fr e un arXiv finti: rispondono con le persone inventate."""

import asyncio
import json
import re
from collections.abc import Iterable
from typing import Any

import httpx

from app.finto.persone import Opera, in_hal, in_openalex, in_theses_fr, opere
from app.testi import normalizza, termini_presenti


def _gruppi(espressione: str) -> list[list[str]]:
    """Da ("a" OR "b") AND ("c") a [[a, b], [c]]."""
    return [re.findall(r'"([^"]+)"', g) for g in espressione.split(" AND ")]


def _corrisponde(x: Opera, gruppi: Iterable[list[str]]) -> bool:
    testo = f"{x.nome_opera} {x.testo}"
    return all(termini_presenti(g, testo) for g in gruppi if g)


class FontiFinte:
    """`guaste`: nomi delle fonti che rispondono con un errore."""

    def __init__(self, guaste: Iterable[str] = (), elenco: list[Opera] | None = None) -> None:
        self.guaste = set(guaste)
        self.opere = opere() if elenco is None else elenco
        self.richieste: list[httpx.Request] = []

    def __call__(self, r: httpx.Request) -> httpx.Response:
        self.richieste.append(r)
        q = dict(r.url.params)
        nome, risposta = {
            "api.openalex.org": ("openalex", self._openalex),
            "api.archives-ouvertes.fr": ("hal", self._hal),
            "theses.fr": ("theses_fr", self._theses_fr),
            "arxiv.org": ("arxiv", self._arxiv),
        }[r.url.host]
        if nome in self.guaste or (
            nome == "openalex" and "openalex_tesi" in self.guaste and "dissertation" in str(r.url)
        ) or (nome == "openalex" and "openalex_paper" in self.guaste
              and "dissertation" not in str(r.url)):
            return httpx.Response(503, text="unavailable")
        return risposta(r, q)

    def _openalex(self, r: httpx.Request, q: dict[str, str]) -> httpx.Response:
        filtri = dict(f.split(":", 1) for f in q.get("filter", "").split(",") if ":" in f)
        tipi = filtri.get("type", "article").split("|")
        trovate = [x for x in self.opere if x.fonte == "openalex" and x.tipo in tipi]
        if anni := filtri.get("publication_year"):
            trovate = [x for x in trovate if x.anno >= int(anni.rstrip("-"))]
        if ids := filtri.get("authorships.author.id"):
            cercati = set(ids.split("|"))
            trovate = [x for x in trovate if cercati & {a[1] for a in x.autori}]
        if firma := filtri.get("raw_author_name.search"):
            parole = set(normalizza(firma).split())
            trovate = [
                x for x in trovate if any(parole <= set(normalizza(a[0]).split())
                                          for a in x.autori)
            ]
        if espressione := q.get("search.title_and_abstract"):
            trovate = [x for x in trovate if _corrisponde(x, _gruppi(espressione))]
        if frase := q.get("search.semantic"):
            parole = {p for p in normalizza(frase).split() if len(p) > 4}
            trovate = [x for x in trovate
                       if len(parole & set(normalizza(x.testo).split())) >= 2]
        if filtri.get("is_retracted") == "false":
            trovate = [x for x in trovate if not x.ritirato]
        if "date" in q.get("sort", ""):
            trovate.sort(key=lambda x: x.anno, reverse=True)
        return self._json({
            "meta": {"count": len(trovate) * 40, "cost_usd": 0.0},
            "results": [in_openalex(x) for x in trovate[: int(q.get("per_page", "25"))]],
        })

    def _hal(self, r: httpx.Request, q: dict[str, str]) -> httpx.Response:
        trovate = [x for x in self.opere if x.fonte == "hal" and _corrisponde(x, _gruppi(q["q"]))]
        if any(x.francese for x in self.opere) and "film cooling" in q["q"]:
            trovate += [x for x in self.opere if x.fonte == "hal" and x.francese]
        return self._json({"response": {"numFound": len(trovate),
                                        "docs": [in_hal(x) for x in trovate]}})

    def _theses_fr(self, r: httpx.Request, q: dict[str, str]) -> httpx.Response:
        mie = {f"s000{x.codice}": x for x in self.opere if x.fonte == "theses_fr"}
        if "/these/" in r.url.path:
            return self._json(in_theses_fr(mie[r.url.path.rsplit("/", 1)[-1]]))
        trovate = [x for x in mie.values() if _corrisponde(x, [re.findall(r'"([^"]+)"', q["q"])])]
        return self._json({"totalHits": len(trovate), "theses": [in_theses_fr(x)
                                                                 for x in trovate]})

    def _arxiv(self, r: httpx.Request, q: dict[str, str]) -> httpx.Response:
        x = next((x for x in self.opere if x.arxiv and r.url.path.endswith(x.arxiv)), None)
        if x is None:
            return httpx.Response(404)
        paragrafi = "".join(f'<p class="ltx_p">{p}</p>' for p in [x.testo, *x.testo_completo])
        return httpx.Response(200, text=f"<html><body>{paragrafi}</body></html>")

    @staticmethod
    def _json(dati: Any) -> httpx.Response:
        return httpx.Response(200, content=json.dumps(dati).encode(),
                              headers={"Content-Type": "application/json"})


def trasporto(guaste: Iterable[str] = (), ritmo: float = 0.0) -> httpx.MockTransport:
    fonti = FontiFinte(guaste)
    if not ritmo:
        return httpx.MockTransport(fonti)

    async def con_calma(r: httpx.Request) -> httpx.Response:
        await asyncio.sleep(ritmo / 5)
        return fonti(r)

    return httpx.MockTransport(con_calma)
