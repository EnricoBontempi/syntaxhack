"""Due password: "demo" per la giuria, "team" per noi. Cookie firmato, tentativi limitati."""

import hashlib
import hmac
import os
import time
from collections import defaultdict, deque
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.avvio import Sistema
from app.config import Config

Ruolo = Literal["demo", "team"]
COOKIE = "talent_dossier"
DURATA = 14 * 24 * 3600
TENTATIVI, FINESTRA = 10, 60.0
rotte = APIRouter()


def sistema(request: Request) -> Sistema:
    return request.app.state.sistema


def _firma(config: Config, testo: str) -> str:
    # Le password entrano nella firma: cambiarle annulla gli accessi vecchi.
    segreto = "|".join([config.segreto_cookie, config.demo_password, config.team_password])
    return hmac.new(segreto.encode(), testo.encode(), hashlib.sha256).hexdigest()


def crea_cookie(config: Config, ruolo: Ruolo, ora: float | None = None) -> str:
    testo = f"{ruolo}.{int((ora or time.time()) + DURATA)}"
    return f"{testo}.{_firma(config, testo)}"


def leggi_cookie(config: Config, cookie: str | None) -> Ruolo | None:
    parti = (cookie or "").split(".")
    if len(parti) != 3 or parti[0] not in ("demo", "team") or not parti[1].isdigit():
        return None
    if not hmac.compare_digest(_firma(config, f"{parti[0]}.{parti[1]}"), parti[2]):
        return None
    return parti[0] if int(parti[1]) > time.time() else None  # type: ignore[return-value]


def ruolo_attuale(request: Request) -> Ruolo | None:
    config = sistema(request).config
    if config.senza_password:
        return "team"
    return leggi_cookie(config, request.cookies.get(COOKIE))


def richiede_accesso(request: Request) -> Ruolo:
    ruolo = ruolo_attuale(request)
    if ruolo is None:
        raise HTTPException(401, "Sign in with the password to continue.")
    return ruolo


Accesso = Annotated[Ruolo, Depends(richiede_accesso)]


class Freno:
    """Al massimo 10 tentativi al minuto per indirizzo."""

    def __init__(self) -> None:
        self._tentativi: dict[str, deque[float]] = defaultdict(deque)

    def passa(self, chi: str) -> bool:
        ora = time.monotonic()
        coda = self._tentativi[chi]
        while coda and coda[0] < ora - FINESTRA:
            coda.popleft()
        if len(coda) >= TENTATIVI:
            return False
        coda.append(ora)
        if len(self._tentativi) > 5000:
            self._tentativi.clear()
        return True


def _indirizzo(request: Request) -> str:
    # L'intestazione vale solo dietro Fly, che la scrive da sé: altrove chiunque può inventarla.
    if os.environ.get("FLY_APP_NAME") and (ip := request.headers.get("fly-client-ip")):
        return ip
    return request.client.host if request.client else "?"


class Password(BaseModel):
    password: str = Field(max_length=200)


@rotte.get("/api/accesso")
async def stato(request: Request) -> dict[str, str | None]:
    return {"ruolo": ruolo_attuale(request)}


@rotte.post("/api/accesso")
async def entra(corpo: Password, request: Request, risposta: Response) -> dict[str, str]:
    config = sistema(request).config
    if not request.app.state.freno.passa(_indirizzo(request)):
        raise HTTPException(429, "Too many attempts. Wait a minute and try again.")
    ruolo: Ruolo | None = None
    prova = corpo.password.encode()
    for nome, giusta in (("team", config.team_password), ("demo", config.demo_password)):
        if giusta and hmac.compare_digest(prova, giusta.encode()):
            ruolo = nome  # type: ignore[assignment]
    if ruolo is None:
        raise HTTPException(401, "That password is not correct.")
    sicuro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    risposta.set_cookie(
        COOKIE, crea_cookie(config, ruolo), max_age=DURATA, httponly=True, samesite="lax",
        secure=sicuro,
    )
    return {"ruolo": ruolo}


@rotte.delete("/api/accesso", status_code=204)
async def esci(risposta: Response) -> None:
    risposta.delete_cookie(COOKIE)
