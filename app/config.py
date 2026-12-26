"""Configurazione: ambiente e file in config/."""

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

RADICE = Path(__file__).resolve().parent.parent

ModoLLM = Literal["vivo", "finto", "coda"]
ModoFonti = Literal["vivo", "registra", "ripeti", "finto"]


class ErroreConfigurazione(Exception):
    pass


def _toml(nome: str) -> dict[str, Any]:
    return tomllib.loads((RADICE / "config" / nome).read_text(encoding="utf-8"))


def _scelta(nome: str, ammessi: tuple[str, ...], predefinito: str) -> Any:
    valore = os.environ.get(nome) or predefinito
    if valore not in ammessi:
        raise ErroreConfigurazione(f"{nome}={valore!r}: valori ammessi {', '.join(ammessi)}")
    return valore


@dataclass
class Config:
    dati: Path
    llm_modo: ModoLLM = "finto"
    fonti_modo: ModoFonti = "finto"
    chiave_anthropic: str = field(default="", repr=False)
    chiave_openalex: str = field(default="", repr=False)
    url_anthropic: str = "https://api.anthropic.com"
    demo_password: str = field(default="", repr=False)
    team_password: str = field(default="", repr=False)
    segreto_cookie: str = field(default="", repr=False)
    senza_password: bool = False
    contatto_rimozione: str = ""
    ritmo_demo: float = 0.0  # secondi per risposta finta: la demo si può seguire con gli occhi
    limiti: dict[str, Any] = field(default_factory=lambda: _toml("limiti.toml"))
    prezzi: dict[str, Any] = field(default_factory=lambda: _toml("prezzi.toml"))
    agenti: dict[str, Any] = field(default_factory=lambda: _toml("agenti.toml"))

    @classmethod
    def da_ambiente(cls) -> "Config":
        config = cls(
            dati=Path(os.environ.get("DATI_DIR") or RADICE / "data"),
            llm_modo=_scelta("LLM_MODO", ("vivo", "finto", "coda"), "finto"),
            fonti_modo=_scelta("FONTI_MODO", ("vivo", "registra", "ripeti", "finto"), "finto"),
            chiave_anthropic=os.environ.get("ANTHROPIC_API_KEY", ""),
            chiave_openalex=os.environ.get("OPENALEX_API_KEY", ""),
            demo_password=os.environ.get("DEMO_PASSWORD", ""),
            team_password=os.environ.get("TEAM_PASSWORD", ""),
            segreto_cookie=os.environ.get("SEGRETO_COOKIE", ""),
            senza_password=os.environ.get("SENZA_PASSWORD") == "1",
            contatto_rimozione=os.environ.get("CONTATTO_RIMOZIONE", ""),
            ritmo_demo=float(os.environ.get("RITMO_DEMO") or 2.0),
        )
        if tetto := os.environ.get("TETTO_GIORNO_USD"):
            config.limiti["giorno"]["usd"] = float(tetto)
        return config

    def controlla(self) -> None:
        """Errori di avvio detti subito, in parole chiare."""
        if self.llm_modo == "vivo" and not self.chiave_anthropic:
            raise ErroreConfigurazione(
                "LLM_MODO=vivo needs ANTHROPIC_API_KEY. Use LLM_MODO=finto to try without a key."
            )
        if not self.senza_password and not (self.demo_password and self.team_password):
            raise ErroreConfigurazione(
                "Set DEMO_PASSWORD and TEAM_PASSWORD, or SENZA_PASSWORD=1 for local use only."
            )
        if not self.senza_password and len(self.segreto_cookie) < 32:
            raise ErroreConfigurazione("SEGRETO_COOKIE must be at least 32 characters long.")
        if self.demo_password and self.demo_password == self.team_password:
            raise ErroreConfigurazione("DEMO_PASSWORD and TEAM_PASSWORD must be different.")
