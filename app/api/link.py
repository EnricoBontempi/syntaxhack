"""Controlla se un link si apre ancora. Per i DOI chiede al registro, che risponde sempre."""

import ipaddress
import time
from typing import Literal
from urllib.parse import quote, urlsplit

import httpx

Stato = Literal["attivo", "non_attivo", "da_verificare"]
GIORNO = 24 * 3600


class ControlloLink:
    def __init__(self, http: httpx.AsyncClient | None = None) -> None:
        self._http = http or httpx.AsyncClient(
            timeout=8.0, follow_redirects=False, headers={"User-Agent": "talent-dossier/0.1"}
        )
        self._noti: dict[str, tuple[float, Stato]] = {}

    async def chiudi(self) -> None:
        await self._http.aclose()

    async def controlla(self, url: str) -> Stato:
        visto = self._noti.get(url)
        if visto and time.time() - visto[0] < GIORNO:
            return visto[1]
        stato = await self._chiedi(url)
        if stato != "da_verificare":
            self._noti[url] = (time.time(), stato)
        return stato

    async def _chiedi(self, url: str) -> Stato:
        parti = urlsplit(url)
        if parti.scheme not in ("http", "https") or not _pubblico(parti.hostname or ""):
            return "da_verificare"
        doi = parti.hostname == "doi.org"
        if doi:
            url = f"https://doi.org/api/handles/{quote(parti.path.lstrip('/'), safe='/')}"
        try:
            async with self._http.stream("GET", url) as r:
                codice = r.status_code
        except httpx.HTTPError:
            return "da_verificare"
        if codice in (404, 410):
            return "non_attivo"
        # Molti editori rispondono 403 ai programmi: non vuol dire che il link sia rotto.
        return "attivo" if codice < 400 else "da_verificare"


def _pubblico(host: str) -> bool:
    if host.endswith((".invalid", ".local", ".internal")) or "." not in host:
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return True
